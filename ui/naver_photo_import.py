"""네이버 경기의 포토 앨범을 찾아 사진을 구글 드라이브 폴더로 옮긴다."""

from __future__ import annotations

import io
import re
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

from contexta.drive import PAGE_SIZE, find_or_create_folder
from ui.naver_album import Album, AlbumPhoto, load_album
from ui.naver_sports import game_id_from_url, read_json


IMPORT_FOLDER_NAME = "네이버 스포츠 사진"
_GAME_API = "https://api-gw.sports.naver.com/schedule/games"
_ALBUM_LIST_API = "https://api-gw.sports.naver.com/news/albums"
_ALBUM_PAGE_SIZE = 18
_MAX_ALBUM_PAGES = 40
_DOWNLOAD_TIMEOUT_SECONDS = 30
_DOWNLOAD_WORKERS = 4
_NAME_MAX = 60
_FORBIDDEN_NAME_CHARS = re.compile(r'[\\/:*?"<>|\x00-\x1f]')
_CAPTION_PREFIX = re.compile(r"^\s*\[[^\]]{1,10}\]\s*")
_PHOTO_ID_IN_NAME = re.compile(r"^(\d+)_")
_BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Referer": "https://m.sports.naver.com/",
}
_EXTENSIONS = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp", "image/gif": ".gif"}


@dataclass(frozen=True)
class GameSummary:
    section: str
    game_date: str
    home_names: tuple[str, ...]
    away_names: tuple[str, ...]
    kickoff: str = ""


@dataclass(frozen=True)
class ImportResult:
    folder_id: str
    uploaded: int
    skipped: int
    failed: tuple[str, ...]


def load_game_summary(
    page_url: str, *, read_json: Callable[[str], object] = read_json
) -> GameSummary:
    """경기 주소에서 종목 구분, 경기일, 두 팀 이름을 읽는다."""
    payload = read_json(f"{_GAME_API}/{game_id_from_url(page_url)}")
    result = payload.get("result") if isinstance(payload, dict) else None
    game = result.get("game") if isinstance(result, dict) else None
    if not isinstance(game, dict):
        raise RuntimeError("네이버 경기 데이터 형식이 올바르지 않습니다.")
    section = _text(game.get("upperCategoryId"))
    game_date = _text(game.get("gameDate"))[:10]
    home = _names(game, "homeTeamShortName", "homeTeamName")
    away = _names(game, "awayTeamShortName", "awayTeamName")
    if not section or not game_date or not home or not away:
        raise RuntimeError("네이버 경기 정보에서 경기일이나 팀 이름을 찾지 못했습니다.")
    return GameSummary(section, game_date, home, away, _text(game.get("gameDateTime")))


def album_title_matches(title: str, game: GameSummary) -> bool:
    """앨범 제목이 '11.21. K리그2 수원 vs 경남' 모양으로 이 경기의 날짜와 두 팀에 맞는지 본다."""
    year, month, day = game.game_date.split("-")
    prefix = f"{int(month)}.{int(day):02d}."
    cleaned = title.strip()
    if not cleaned.startswith(prefix):
        return False
    for home in game.home_names:
        for away in game.away_names:
            if cleaned.endswith(f"{home} vs {away}") or cleaned.endswith(f"{away} vs {home}"):
                return True
    return False


def find_game_album(
    game: GameSummary,
    *,
    read_json: Callable[[str], object] = read_json,
    max_pages: int = _MAX_ALBUM_PAGES,
) -> tuple[str, str, int]:
    """종목 앨범 목록에서 이 경기의 앨범을 찾아 (앨범 번호, 제목, 사진 수)를 돌려준다."""
    year = game.game_date[:4]
    page = 1
    last_page = max_pages
    while page <= min(max_pages, last_page):
        payload = read_json(
            f"{_ALBUM_LIST_API}?section={game.section}&page={page}"
            f"&pageSize={_ALBUM_PAGE_SIZE}&previewCount=2"
        )
        result = payload.get("result") if isinstance(payload, dict) else None
        albums = result.get("albums") if isinstance(result, dict) else None
        if not isinstance(albums, list):
            raise RuntimeError("네이버 앨범 목록 형식이 올바르지 않습니다.")
        total_pages = result.get("totalAlbumPageCount")
        if isinstance(total_pages, int) and total_pages > 0:
            last_page = total_pages
        for album in albums:
            if not isinstance(album, dict):
                continue
            title = _text(album.get("title"))
            if not album_title_matches(title, game) or not _year_matches(album, year):
                continue
            count = album.get("photoCount")
            return str(album.get("id")), title, count if isinstance(count, int) else 0
        page += 1
    raise RuntimeError(
        f"네이버 포토에서 {game.game_date} 경기 앨범을 찾지 못했습니다. "
        "아직 올라오지 않았거나 앨범 제목이 달라서일 수 있습니다."
    )


def load_game_album(page_url: str, *, read_json: Callable[[str], object] = read_json) -> Album:
    """경기 주소에서 앨범을 찾아 모든 사진과 캡션을 읽는다."""
    game = load_game_summary(page_url, read_json=read_json)
    album_id, title, _ = find_game_album(game, read_json=read_json)
    album = load_album(
        f"https://m.sports.naver.com/{game.section}/photo/viewer?albumId={album_id}",
        read_json=read_json,
    )
    return Album(album_id=album.album_id, title=album.title or title, photos=album.photos)


def photo_file_name(photo: AlbumPhoto, extension: str = ".jpg") -> str:
    """'사진번호_캡션.jpg' 이름을 만든다. 캡션이 없으면 사진번호만 쓴다."""
    caption = _CAPTION_PREFIX.sub("", photo.title).strip()
    caption = _FORBIDDEN_NAME_CHARS.sub(" ", caption)
    caption = re.sub(r"\s+", " ", caption).strip(" .'\"")[:_NAME_MAX].strip()
    stem = f"{photo.photo_id}_{caption}" if caption else photo.photo_id
    return f"{stem}{extension}"


def photo_description(photo: AlbumPhoto, album_title: str) -> str:
    lines = [photo.title or "(캡션 없음)"]
    if photo.office_name:
        lines.append(f"출처: {photo.office_name} (네이버 스포츠)")
    if album_title:
        lines.append(f"앨범: {album_title}")
    return "\n".join(lines)


def download_photo(
    photo: AlbumPhoto, *, get: Callable[..., object] | None = None
) -> tuple[bytes, str]:
    """원본 이미지를 받아 (바이트, 확장자)를 돌려준다."""
    if get is None:
        import requests

        get = requests.get
    response = get(photo.image_url, headers=_BROWSER_HEADERS, timeout=_DOWNLOAD_TIMEOUT_SECONDS)
    if response.status_code >= 400:
        raise RuntimeError(f"사진을 받지 못했습니다: HTTP {response.status_code}")
    content = response.content
    if not content:
        raise RuntimeError("사진 응답이 비어 있습니다.")
    content_type = str(response.headers.get("content-type", "")).split(";")[0].strip().lower()
    return content, _EXTENSIONS.get(content_type) or _extension_from_url(photo.image_url)


def existing_photo_ids(service, folder_id: str) -> set[str]:
    """폴더에 이미 올라간 네이버 사진 번호. appProperties와 '번호_' 이름을 모두 본다."""
    query = f"'{folder_id}' in parents and trashed = false"
    found: set[str] = set()
    page_token = None
    while True:
        response = (
            service.files()
            .list(
                q=query,
                pageSize=PAGE_SIZE,
                fields="nextPageToken, files(name, appProperties)",
                pageToken=page_token,
            )
            .execute()
        )
        for item in response.get("files", []):
            marked = (item.get("appProperties") or {}).get("naverPhotoId")
            if marked:
                found.add(str(marked))
            matched = _PHOTO_ID_IN_NAME.match(str(item.get("name", "")))
            if matched:
                found.add(matched.group(1))
        page_token = response.get("nextPageToken")
        if not page_token:
            return found


def import_album_photos(
    service,
    parent_folder_id: str,
    album: Album,
    *,
    download: Callable[[AlbumPhoto], tuple[bytes, str]] = download_photo,
    upload: Callable[..., str] | None = None,
    progress: Callable[[int, int], None] | None = None,
    folder_name: str = IMPORT_FOLDER_NAME,
    max_workers: int = _DOWNLOAD_WORKERS,
) -> ImportResult:
    """앨범 사진을 '네이버 스포츠 사진' 하위 폴더에 올린다. 이미 올린 사진은 건너뛴다."""
    upload_file = upload or upload_photo
    folder_id = find_or_create_folder(service, parent_folder_id, folder_name)
    done_ids = existing_photo_ids(service, folder_id)
    pending = [photo for photo in album.photos if photo.photo_id not in done_ids]
    skipped = len(album.photos) - len(pending)
    total = len(album.photos)
    if progress is not None:
        progress(skipped, total)
    uploaded = 0
    failed: list[str] = []
    batch = max(1, max_workers * 2)
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        for start in range(0, len(pending), batch):
            chunk = pending[start : start + batch]
            futures = [(photo, executor.submit(download, photo)) for photo in chunk]
            for photo, future in futures:
                try:
                    content, extension = future.result()
                    upload_file(
                        service,
                        folder_id,
                        photo_file_name(photo, extension),
                        content,
                        photo_description(photo, album.title),
                        {"naverPhotoId": photo.photo_id, "naverAlbumId": album.album_id},
                    )
                    uploaded += 1
                except Exception as error:
                    failed.append(f"{photo.photo_id}: {error}")
                if progress is not None:
                    progress(skipped + uploaded + len(failed), total)
    return ImportResult(folder_id, uploaded, skipped, tuple(failed))


def upload_photo(
    service,
    folder_id: str,
    name: str,
    content: bytes,
    description: str,
    app_properties: dict[str, str],
) -> str:
    """사진 한 장을 올리고 파일 ID를 돌려준다."""
    from googleapiclient.http import MediaIoBaseUpload

    mime = "image/png" if name.endswith(".png") else "image/webp" if name.endswith(".webp") else (
        "image/gif" if name.endswith(".gif") else "image/jpeg"
    )
    media = MediaIoBaseUpload(io.BytesIO(content), mimetype=mime, resumable=False)
    created = (
        service.files()
        .create(
            body={
                "name": name,
                "parents": [folder_id],
                "description": description,
                "appProperties": app_properties,
            },
            media_body=media,
            fields="id",
        )
        .execute()
    )
    return created["id"]


def _text(value: object) -> str:
    return value.strip() if isinstance(value, str) else ""


def _names(game: dict, *keys: str) -> tuple[str, ...]:
    names: list[str] = []
    for key in keys:
        name = _text(game.get(key))
        if name and name not in names:
            names.append(name)
    return tuple(names)


def _year_matches(album: dict, year: str) -> bool:
    """미리보기 사진이 있으면 올해 사진인지 확인한다. 없으면 제목만 믿는다."""
    previews = album.get("photoList")
    if not isinstance(previews, list):
        return True
    stamps = [_text(photo.get("createTime")) for photo in previews if isinstance(photo, dict)]
    stamps = [stamp for stamp in stamps if stamp]
    return not stamps or all(stamp.startswith(year) for stamp in stamps)


def _extension_from_url(url: str) -> str:
    matched = re.search(r"\.(jpe?g|png|webp|gif)(?:\?|$)", url, re.IGNORECASE)
    if matched is None:
        return ".jpg"
    extension = matched.group(1).lower()
    return ".jpg" if extension == "jpeg" else f".{extension}"
