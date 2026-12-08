"""네이버 포토 앨범에서 사진과 캡션을 가져온다."""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass

from ui.naver_sports import read_json


_ALBUM_ID_PATTERN = re.compile(r"[?&]albumId=(\d+)")
_ALBUM_API = "https://api-gw.sports.naver.com/news/albums"


@dataclass(frozen=True)
class AlbumPhoto:
    photo_id: str
    album_id: str
    title: str
    image_url: str
    office_name: str


@dataclass(frozen=True)
class Album:
    album_id: str
    title: str
    photos: tuple[AlbumPhoto, ...]


def album_id_from_url(url: str) -> str:
    """주소에서 albumId={숫자} 파라미터를 꺼낸다."""
    matched = _ALBUM_ID_PATTERN.search(url.strip())
    if matched is None:
        raise RuntimeError("네이버 앨범 주소를 확인하지 못했습니다.")
    return matched.group(1)


def load_album(
    album_url: str, *, read_json: Callable[[str], object] = read_json
) -> Album:
    """앨범 주소에서 모든 사진과 캡션을 가져온다."""
    album_id = album_id_from_url(album_url)
    photos: list[AlbumPhoto] = []
    page = 1
    page_size = 20

    while True:
        url = f"{_ALBUM_API}/{album_id}/photos?page={page}&pageSize={page_size}"
        payload = read_json(url)
        result = _extract_result(payload)
        
        for photo_data in _extract_photos(result):
            photo = _parse_photo(photo_data, album_id)
            if photo is not None:
                photos.append(photo)
        
        if not _has_next(result):
            break
        page += 1

    album_title = _get_album_title(album_id, read_json=read_json)
    
    return Album(
        album_id=album_id,
        title=album_title,
        photos=tuple(photos),
    )


def _get_album_title(
    album_id: str, *, read_json: Callable[[str], object] = read_json
) -> str:
    """앨범 제목을 surrounding API에서 가져온다. 실패하면 빈 문자열."""
    try:
        url = f"{_ALBUM_API}/{album_id}/surrounding"
        payload = read_json(url)
        result = _extract_result(payload)
        albums = result.get("albums")
        if isinstance(albums, list):
            for album in albums:
                if isinstance(album, dict):
                    aid = str(album.get("albumId", ""))
                    if aid == album_id:
                        title = album.get("title")
                        if isinstance(title, str):
                            return title.strip()
        return ""
    except Exception:
        return ""


def _extract_result(payload: object) -> dict:
    """페이로드에서 result를 꺼낸다."""
    if not isinstance(payload, dict):
        raise RuntimeError("네이버 앨범 데이터 형식이 올바르지 않습니다.")
    result = payload.get("result")
    if not isinstance(result, dict):
        raise RuntimeError("네이버 앨범 데이터 형식이 올바르지 않습니다.")
    return result


def _extract_photos(result: dict) -> list:
    """result에서 photos 리스트를 꺼낸다."""
    photos = result.get("photos")
    if not isinstance(photos, list):
        raise RuntimeError("네이버 앨범 데이터 형식이 올바르지 않습니다.")
    return photos


def _has_next(result: dict) -> bool:
    """다음 페이지가 있는지 확인한다."""
    has_next = result.get("hasNext")
    return has_next is True


def _parse_photo(photo_data: object, album_id: str) -> AlbumPhoto | None:
    """사진 데이터를 파싱한다. 필수 필드가 없으면 None."""
    if not isinstance(photo_data, dict):
        return None
    
    photo_id = photo_data.get("id")
    if not photo_id:
        return None
    
    image_url = photo_data.get("image")
    if not isinstance(image_url, str) or not image_url.strip():
        return None
    
    title = photo_data.get("title")
    if not isinstance(title, str):
        title = ""
    
    office_name = photo_data.get("officeName")
    if not isinstance(office_name, str):
        office_name = ""
    
    return AlbumPhoto(
        photo_id=str(photo_id),
        album_id=album_id,
        title=title.strip(),
        image_url=image_url.strip(),
        office_name=office_name.strip(),
    )


def find_photos_by_player_name(
    photos: tuple[AlbumPhoto, ...], player_name: str
) -> tuple[AlbumPhoto, ...]:
    """선수 이름이 캡션에 포함된 사진들을 찾는다.
    
    이름 매칭 규칙:
    - 선수 이름이 캡션에 substring으로 포함
    - 쉼표(,)나 하이픈(-)으로 구분된 이름도 각각 매칭
    """
    if not player_name.strip():
        return ()
    
    name = player_name.strip()
    matched: list[AlbumPhoto] = []
    
    for photo in photos:
        if _name_in_caption(name, photo.title):
            matched.append(photo)
    
    return tuple(matched)


def _name_in_caption(player_name: str, caption: str) -> bool:
    """선수 이름이 캡션에 있는지 확인한다."""
    if not caption:
        return False
    
    if player_name in caption:
        return True
    
    for separator in [",", "-"]:
        if separator in caption:
            parts = [part.strip() for part in caption.split(separator)]
            if any(player_name in part for part in parts):
                return True
    
    return False
