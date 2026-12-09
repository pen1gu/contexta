"""드라이브 썸네일을 디스크에 캐시한다. 키는 파일 ID, 내용이 바뀌면 md5로 구분한다."""

from __future__ import annotations

import json
import logging
import os
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from contexta.drive import (
    TokenExpiredError,
    download_thumbnail,
    fresh_thumbnail_urls,
    list_image_files_in_tree,
)

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CACHE_DIR = PROJECT_ROOT / ".cache" / "thumbnails"
PREFETCH_WORKERS = 8
_SAFE_ID = re.compile(r"^[A-Za-z0-9_-]+$")
_INDEX_NAME = "index.json"

_lock = threading.RLock()
_state_lock = threading.Lock()
_prefetch_thread: threading.Thread | None = None
_prefetch_checked_at: dict[str, float] = {}
PREFETCH_RECHECK_SECONDS = 600
_index: dict[str, str] | None = None


def _replace_with_retry(temporary: Path, path: Path, attempts: int = 10) -> None:
    """윈도우에서는 다른 스레드가 대상 파일을 읽는 순간 바꿔치기가 거부될 수 있어 잠깐 기다렸다 다시 한다."""
    for attempt in range(attempts):
        try:
            os.replace(temporary, path)
            return
        except PermissionError:
            if attempt == attempts - 1:
                temporary.unlink(missing_ok=True)
                raise
            time.sleep(0.05 * (attempt + 1))


def _path_for(file_id: str) -> Path | None:
    if not file_id or not _SAFE_ID.match(file_id):
        return None
    return CACHE_DIR / f"{file_id}.img"


def _index_path() -> Path:
    return CACHE_DIR / _INDEX_NAME


def _load_index() -> dict[str, str]:
    global _index
    if _index is None:
        try:
            loaded = json.loads(_index_path().read_text(encoding="utf-8"))
            _index = {str(k): str(v) for k, v in loaded.items()} if isinstance(loaded, dict) else {}
        except (OSError, ValueError):
            _index = {}
    return _index


def _save_index() -> None:
    if _index is None:
        return
    path = _index_path()
    temporary = path.with_suffix(f".json.{os.getpid()}.{threading.get_ident()}.tmp")
    temporary.write_text(json.dumps(_index, ensure_ascii=False), encoding="utf-8")
    _replace_with_retry(temporary, path)


def read_thumbnail(file_id: str) -> bytes | None:
    """캐시에 있으면 썸네일 바이트, 없으면 None."""
    path = _path_for(file_id)
    if path is None:
        return None
    try:
        data = path.read_bytes()
    except OSError:
        return None
    return data or None


def write_thumbnail(file_id: str, data: bytes, md5: str = "") -> None:
    """임시 파일에 쓴 뒤 바꿔치기해서 다른 스레드가 반쯤 쓴 파일을 읽지 않게 한다."""
    path = _path_for(file_id)
    if path is None or not data:
        return
    with _lock:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(f".img.{os.getpid()}.{threading.get_ident()}.tmp")
        temporary.write_bytes(data)
        _replace_with_retry(temporary, path)
        if md5:
            index = _load_index()
            if index.get(file_id) != md5:
                index[file_id] = md5
                _save_index()


def is_current(file_id: str, md5: str) -> bool:
    path = _path_for(file_id)
    if path is None or not path.is_file():
        return False
    if not md5:
        return True
    with _lock:
        stored = _load_index().get(file_id)
    return stored is None or stored == md5


def fetch_thumbnails(service, credentials, files: list[dict]) -> int:
    """캐시에 없거나 내용이 바뀐 파일만 받는다. 새로 저장한 장수를 돌려준다."""
    from contexta.auth import access_token, refresh_access_token

    todo = [
        item
        for item in files
        if isinstance(item.get("id"), str)
        and not is_current(item["id"], str(item.get("md5Checksum") or ""))
    ]
    if not todo:
        return 0
    links = fresh_thumbnail_urls(service, [item["id"] for item in todo], size=800)
    md5_by_id = {item["id"]: str(item.get("md5Checksum") or "") for item in todo}
    token = access_token(credentials)
    saved = 0

    def fetch(file_id: str, url: str, tok: str) -> tuple[str, bytes | None, bool]:
        try:
            return file_id, download_thumbnail(url, tok), False
        except TokenExpiredError:
            return file_id, None, True
        except Exception:
            return file_id, None, False

    items = [(fid, url) for fid, url in links.items()]
    with ThreadPoolExecutor(max_workers=PREFETCH_WORKERS) as pool:
        results = list(pool.map(lambda pair: fetch(pair[0], pair[1], token), items))
    expired = [(fid, links[fid]) for fid, data, exp in results if exp]
    done = [(fid, data) for fid, data, _ in results if data]
    if expired:
        token = refresh_access_token(credentials)
        with ThreadPoolExecutor(max_workers=PREFETCH_WORKERS) as pool:
            retried = list(pool.map(lambda pair: fetch(pair[0], pair[1], token), expired))
        done.extend((fid, data) for fid, data, _ in retried if data)
    for fid, data in done:
        write_thumbnail(fid, data, md5_by_id.get(fid, ""))
        saved += 1
    return saved


def _prefetch_worker(folder_ids: tuple[str, ...]) -> None:
    from contexta.auth import build_drive_service, load_saved_credentials

    started = time.perf_counter()
    try:
        credentials = load_saved_credentials()
        service = build_drive_service(credentials)
        total_saved = 0
        total_files = 0
        for folder_id in folder_ids:
            files = list_image_files_in_tree(service, folder_id)
            images = [f for f in files if str(f.get("mimeType") or "").startswith("image/")]
            total_files += len(images)
            total_saved += fetch_thumbnails(service, credentials, images)
            _prefetch_checked_at[folder_id] = time.monotonic()
        logger.info(
            "썸네일 미리 받기 완료: 파일 %s장, 새로 저장 %s장, %.1f초",
            total_files,
            total_saved,
            time.perf_counter() - started,
        )
    except Exception:
        logger.exception("썸네일 미리 받기에 실패했습니다.")


def start_prefetch(folder_ids: list[str]) -> bool:
    """백그라운드 스레드로 미리 받는다. 이미 돌고 있으면 새로 시작하지 않는다."""
    global _prefetch_thread
    wanted = tuple(dict.fromkeys(f.strip() for f in folder_ids if isinstance(f, str) and f.strip()))
    if not wanted:
        return False
    with _state_lock:
        if _prefetch_thread is not None and _prefetch_thread.is_alive():
            return False
        now = time.monotonic()
        if all(now - _prefetch_checked_at.get(folder, float("-inf")) < PREFETCH_RECHECK_SECONDS for folder in wanted):
            return False
        for folder in wanted:
            _prefetch_checked_at[folder] = now
        _prefetch_thread = threading.Thread(
            target=_prefetch_worker, args=(wanted,), name="thumbnail-prefetch", daemon=True
        )
        _prefetch_thread.start()
        return True