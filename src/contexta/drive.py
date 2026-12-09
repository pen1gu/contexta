"""내 드라이브 폴더의 직계 이미지 목록과 썸네일 다운로드."""

from __future__ import annotations

import re
import time
import urllib.parse
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed

PAGE_SIZE = 100
MAX_WORKERS = 4
MAX_DOWNLOAD_ATTEMPTS = 5
_REQUEST_TIMEOUT_SECONDS = 30
_SIZE_SUFFIX = re.compile(r"=s\d+")
_FOLDER_MIME = "application/vnd.google-apps.folder"
_SHORTCUT_MIME = "application/vnd.google-apps.shortcut"
_TREE_FIELDS = (
    "nextPageToken, files(id, name, mimeType, md5Checksum, thumbnailLink, webViewLink, "
    "description, appProperties, imageMediaMetadata(time), "
    "shortcutDetails(targetId, targetMimeType))"
)
_RATE_LIMIT_REASONS = {"rateLimitExceeded", "userRateLimitExceeded"}
_DRIVE_FOLDER_URL_PATTERN = re.compile(
    r"drive\.google\.com/(?:drive/(?:u/\d+/)?folders/|open\?id=)([a-zA-Z0-9_-]+)"
)


class TokenExpiredError(Exception):
    """썸네일 요청이 401일 때. 호출자가 토큰을 갱신한 뒤 다시 받는다."""


class ThumbnailDownloadError(Exception):
    """한 장의 썸네일을 받지 못했을 때."""


def parse_folder_id(input_text: str) -> str:
    """드라이브 폴더 URL 또는 ID를 받아 ID를 반환한다.
    
    지원하는 URL 형식:
    - https://drive.google.com/drive/folders/1a2b3c4d5e6f
    - https://drive.google.com/drive/u/0/folders/1a2b3c4d5e6f
    - https://drive.google.com/open?id=1a2b3c4d5e6f
    
    URL이 아니면 입력을 그대로 ID로 반환한다.
    """
    text = input_text.strip()
    if not text:
        return ""
    
    match = _DRIVE_FOLDER_URL_PATTERN.search(text)
    if match:
        return match.group(1)
    
    return text


def rewrite_thumbnail_url(url: str) -> str:
    """`=s220` 같은 크기 접미사를 `=s800`으로 바꾼다. 없으면 붙인다."""
    if _SIZE_SUFFIX.search(url):
        return _SIZE_SUFFIX.sub("=s800", url, count=1)
    return f"{url}=s800"


def list_image_files(service, folder_id: str) -> list[dict]:
    """폴더 직계 파일만 가져온다. 공유 드라이브 옵션은 쓰지 않는다."""
    query = _folder_query(folder_id.strip())
    files: list[dict] = []
    page_token = None
    while True:
        response = (
            service.files()
            .list(
                q=query,
                pageSize=PAGE_SIZE,
                fields="nextPageToken, files(id, name, mimeType, md5Checksum, thumbnailLink, webViewLink)",
                pageToken=page_token,
            )
            .execute()
        )
        files.extend(response.get("files", []))
        page_token = response.get("nextPageToken")
        if not page_token:
            return files


def list_image_files_in_tree(service, folder_id: str) -> list[dict]:
    """폴더와 그 아래 모든 하위 폴더의 이미지를 가져온다.

    이미 들른 폴더는 다시 들어가지 않아 바로가기나 순환으로 무한 반복하지 않는다.
    폴더 바로가기는 대상 폴더로 들어가고, 이미지 바로가기는 대상이 목록에 없을 때만 대상 파일로 넣는다.
    같은 파일은 한 번만 넣는다.
    """
    images: list[dict] = []
    seen_files: set[str] = set()
    visited: set[str] = set()
    queue = [folder_id.strip()]
    shortcut_targets: list[str] = []
    while queue:
        current = queue.pop(0)
        if current in visited:
            continue
        visited.add(current)
        for item in _list_children(service, current):
            mime = str(item.get("mimeType") or "")
            item_id = str(item.get("id") or "")
            if mime == _FOLDER_MIME:
                queue.append(item_id)
            elif mime == _SHORTCUT_MIME:
                details = item.get("shortcutDetails") or {}
                target_id = str(details.get("targetId") or "")
                target_mime = str(details.get("targetMimeType") or "")
                if not target_id:
                    continue
                if target_mime == _FOLDER_MIME:
                    queue.append(target_id)
                elif target_mime.startswith("image/"):
                    shortcut_targets.append(target_id)
            elif mime.startswith("image/") and item_id not in seen_files:
                seen_files.add(item_id)
                images.append(item)
    for target_id in shortcut_targets:
        if target_id in seen_files:
            continue
        target = _get_file(service, target_id)
        if target is None or target.get("trashed") is True:
            continue
        seen_files.add(target_id)
        images.append(target)
    return images


def _list_children(service, folder_id: str) -> list[dict]:
    query = f"'{_escape_query(folder_id)}' in parents and trashed = false"
    files: list[dict] = []
    page_token = None
    while True:
        response = (
            service.files()
            .list(q=query, pageSize=PAGE_SIZE, fields=_TREE_FIELDS, pageToken=page_token)
            .execute()
        )
        files.extend(response.get("files", []))
        page_token = response.get("nextPageToken")
        if not page_token:
            return files


def _get_file(service, file_id: str) -> dict | None:
    try:
        return (
            service.files()
            .get(
                fileId=file_id,
                fields=(
                    "id, name, mimeType, md5Checksum, thumbnailLink, webViewLink, trashed, "
                    "description, appProperties, imageMediaMetadata(time)"
                ),
            )
            .execute()
        )
    except Exception:
        return None


def download_thumbnail(
    url: str,
    access_token: str,
    *,
    sleep: Callable[[float], None] = time.sleep,
) -> bytes:
    """Authorization 헤더를 붙여 썸네일을 받는다.

    429와 rate limit 계열 403은 1, 2, 4, 8초 간격으로 최대 5회 시도한다.
    """
    import requests

    sized_url = rewrite_thumbnail_url(url)
    headers = {"Authorization": f"Bearer {access_token}"}
    for attempt in range(MAX_DOWNLOAD_ATTEMPTS):
        with requests.get(
            sized_url,
            headers=headers,
            timeout=_REQUEST_TIMEOUT_SECONDS,
        ) as response:
            if response.status_code == 401:
                raise TokenExpiredError("액세스 토큰이 만료되었습니다.")
            if _is_rate_limited(response):
                if attempt == MAX_DOWNLOAD_ATTEMPTS - 1:
                    raise ThumbnailDownloadError(
                        f"썸네일 다운로드가 속도 제한으로 실패했습니다: HTTP {response.status_code}"
                    )
                delay = float(2**attempt)
            elif response.status_code >= 400:
                raise ThumbnailDownloadError(
                    f"썸네일 다운로드 실패: HTTP {response.status_code}"
                )
            else:
                content = response.content
                delay = None
        if delay is not None:
            sleep(delay)
            continue
        if not content:
            raise ThumbnailDownloadError("썸네일 응답이 비어 있습니다.")
        return content
    raise ThumbnailDownloadError("썸네일 다운로드에 실패했습니다.")


def fresh_thumbnail_urls(service, file_ids: list[str], *, size: int = 400) -> dict[str, str]:
    """저장해 둔 썸네일 링크는 몇 시간 뒤 만료되므로, 파일 ID로 새 링크를 한꺼번에 받는다."""
    urls: dict[str, str] = {}

    def collect(request_id, response, exception):
        if exception is not None or not isinstance(response, dict):
            return
        link = response.get("thumbnailLink")
        if isinstance(link, str) and link:
            urls[request_id] = re.sub(r"=s\d+$", f"=s{size}", link)

    for start in range(0, len(file_ids), 100):
        batch = service.new_batch_http_request(callback=collect)
        for file_id in file_ids[start : start + 100]:
            batch.add(
                service.files().get(fileId=file_id, fields="thumbnailLink", supportsAllDrives=True),
                request_id=file_id,
            )
        batch.execute()
    return urls


def download_thumbnails(
    items: list[tuple[str, str]],
    access_token: str,
    *,
    max_workers: int = MAX_WORKERS,
) -> dict[str, bytes | BaseException]:
    """제한된 스레드풀로 썸네일을 받는다. 장별 예외는 값으로 돌려 스캔이 멈추지 않게 한다."""
    results: dict[str, bytes | BaseException] = {}
    if not items:
        return results
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {
            executor.submit(download_thumbnail, url, access_token): key
            for key, url in items
        }
        for future in as_completed(futures):
            key = futures[future]
            try:
                results[key] = future.result()
            except Exception as error:
                results[key] = error
    return results


def _folder_query(folder_id: str) -> str:
    escaped = folder_id.replace("\\", "\\\\").replace("'", "\\'")
    return (
        f"'{escaped}' in parents "
        "and mimeType contains 'image/' "
        "and trashed = false"
    )


def _is_rate_limited(response) -> bool:
    if response.status_code == 429:
        return True
    if response.status_code != 403:
        return False
    body = response.text.lower()
    if "rate limit" in body or "ratelimit" in body.replace(" ", ""):
        return True
    try:
        payload = response.json()
    except ValueError:
        return False
    error = payload.get("error")
    if not isinstance(error, dict):
        return False
    reasons = {
        str(item.get("reason", ""))
        for item in error.get("errors", [])
        if isinstance(item, dict)
    }
    return bool(reasons & _RATE_LIMIT_REASONS)


def find_or_create_folder(service, parent_folder_id: str, folder_name: str) -> str:
    """부모 폴더 안에서 이름으로 폴더를 찾거나 없으면 만든다. 폴더 ID를 반환한다."""
    folder_name_clean = folder_name.strip()
    if not folder_name_clean:
        raise ValueError("폴더 이름이 비어 있습니다.")
    
    # 먼저 같은 이름의 폴더가 있는지 검색
    query = (
        f"'{parent_folder_id}' in parents "
        f"and mimeType = 'application/vnd.google-apps.folder' "
        f"and name = '{_escape_query(folder_name_clean)}' "
        "and trashed = false"
    )
    response = (
        service.files()
        .list(q=query, pageSize=1, fields="files(id, name)")
        .execute()
    )
    files = response.get("files", [])
    if files:
        return files[0]["id"]
    
    # 없으면 새로 만든다
    folder_metadata = {
        "name": folder_name_clean,
        "mimeType": "application/vnd.google-apps.folder",
        "parents": [parent_folder_id],
    }
    folder = service.files().create(body=folder_metadata, fields="id").execute()
    return folder["id"]


def create_shortcuts_to_folder(
    service, file_ids: list[str], target_folder_id: str, existing_target_ids: set[str] | None = None
) -> tuple[int, int]:
    """파일들에 대한 바로가기를 대상 폴더에 생성한다. (새로 생성된 개수, 이미 존재하여 건너뛴 개수) 반환
    
    바로가기(shortcut)를 사용합니다:
    - 장점: 용량을 거의 사용하지 않음 (~1KB), 빠른 생성, 원본 파일 최신 상태 유지
    - 단점: 원본 파일이 삭제되면 바로가기도 작동하지 않음
    
    사진기자의 경우 빠른 정리와 공유가 중요하므로 바로가기가 더 적합합니다.
    """
    if existing_target_ids is None:
        existing_target_ids = _get_folder_shortcut_targets(service, target_folder_id)
    
    created_count = 0
    skipped_count = 0
    
    for file_id in file_ids:
        try:
            # 원본 파일 정보 가져오기
            original = service.files().get(fileId=file_id, fields="name,mimeType").execute()
            file_name = original.get("name", "")
            
            # 같은 원본을 가리키는 바로가기가 이미 있으면 건너뛰기
            if file_id in existing_target_ids:
                skipped_count += 1
                continue
            
            # 바로가기 생성
            shortcut_metadata = {
                "name": file_name,
                "mimeType": "application/vnd.google-apps.shortcut",
                "shortcutDetails": {
                    "targetId": file_id,
                },
                "parents": [target_folder_id],
            }
            service.files().create(body=shortcut_metadata, fields="id").execute()
            existing_target_ids.add(file_id)
            created_count += 1
        except Exception:
            # 개별 바로가기 생성 실패는 건너뛰고 계속 진행
            continue
    
    return created_count, skipped_count


def _get_folder_shortcut_targets(service, folder_id: str) -> set[str]:
    """폴더 안에 있는 바로가기들이 가리키는 원본 파일 ID 목록을 가져온다."""
    query = (
        f"'{folder_id}' in parents "
        "and mimeType = 'application/vnd.google-apps.shortcut' "
        "and trashed = false"
    )
    targets: set[str] = set()
    page_token = None
    
    while True:
        response = (
            service.files()
            .list(
                q=query,
                pageSize=PAGE_SIZE,
                fields="nextPageToken, files(shortcutDetails(targetId))",
                pageToken=page_token,
            )
            .execute()
        )
        for file_item in response.get("files", []):
            target_id = (file_item.get("shortcutDetails") or {}).get("targetId")
            if target_id:
                targets.add(target_id)
        page_token = response.get("nextPageToken")
        if not page_token:
            break
    
    return targets


def _get_folder_file_names(service, folder_id: str) -> set[str]:
    """폴더 안의 모든 파일 이름 목록을 가져온다."""
    query = f"'{folder_id}' in parents and trashed = false"
    names: set[str] = set()
    page_token = None
    
    while True:
        response = (
            service.files()
            .list(q=query, pageSize=PAGE_SIZE, fields="nextPageToken, files(name)", pageToken=page_token)
            .execute()
        )
        for file_item in response.get("files", []):
            if "name" in file_item:
                names.add(file_item["name"])
        page_token = response.get("nextPageToken")
        if not page_token:
            break
    
    return names


def _escape_query(text: str) -> str:
    """Drive API 쿼리 문자열에서 이스케이프가 필요한 문자를 처리한다."""
    return text.replace("\\", "\\\\").replace("'", "\\'")
