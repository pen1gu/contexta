"""썸네일 디스크 캐시와 미리 받기."""

from __future__ import annotations

import pytest

from contexta import thumbnail_cache


@pytest.fixture(autouse=True)
def cache_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(thumbnail_cache, "CACHE_DIR", tmp_path / "thumbnails")
    monkeypatch.setattr(thumbnail_cache, "_index", None)
    monkeypatch.setattr(thumbnail_cache, "_prefetch_checked_at", {})
    monkeypatch.setattr(thumbnail_cache, "_prefetch_thread", None)
    return tmp_path


def test_write_then_read_roundtrip():
    assert thumbnail_cache.read_thumbnail("abc") is None
    thumbnail_cache.write_thumbnail("abc", b"image-bytes", "md5-1")
    assert thumbnail_cache.read_thumbnail("abc") == b"image-bytes"


def test_changed_md5_is_not_current():
    thumbnail_cache.write_thumbnail("abc", b"old", "md5-1")
    assert thumbnail_cache.is_current("abc", "md5-1")
    assert not thumbnail_cache.is_current("abc", "md5-2")
    assert not thumbnail_cache.is_current("missing", "md5-1")


def test_unsafe_file_id_is_ignored():
    thumbnail_cache.write_thumbnail("../escape", b"x")
    assert thumbnail_cache.read_thumbnail("../escape") is None


def test_fetch_only_downloads_missing_or_changed(monkeypatch):
    thumbnail_cache.write_thumbnail("same", b"cached", "m1")
    thumbnail_cache.write_thumbnail("changed", b"old", "m1")
    asked: list[list[str]] = []

    def fake_links(service, file_ids, *, size=400):
        asked.append(list(file_ids))
        return {fid: f"https://example/{fid}" for fid in file_ids}

    monkeypatch.setattr(thumbnail_cache, "fresh_thumbnail_urls", fake_links)
    monkeypatch.setattr(thumbnail_cache, "download_thumbnail", lambda url, token: b"new-" + url.rsplit("/", 1)[1].encode())
    monkeypatch.setattr("contexta.auth.access_token", lambda credentials: "token")

    files = [
        {"id": "same", "md5Checksum": "m1"},
        {"id": "changed", "md5Checksum": "m2"},
        {"id": "new", "md5Checksum": "m3"},
    ]
    saved = thumbnail_cache.fetch_thumbnails(None, None, files)
    assert saved == 2
    assert sorted(asked[0]) == ["changed", "new"]
    assert thumbnail_cache.read_thumbnail("same") == b"cached"
    assert thumbnail_cache.read_thumbnail("changed") == b"new-changed"
    assert thumbnail_cache.read_thumbnail("new") == b"new-new"
    assert thumbnail_cache.is_current("changed", "m2")


def test_scan_download_batch_uses_disk_cache(monkeypatch):
    from contexta import scan

    thumbnail_cache.write_thumbnail("cached", b"from-disk")
    remote_calls: list[list[tuple[str, str]]] = []

    def fake_remote(credentials, items):
        remote_calls.append(list(items))
        return {key: b"from-drive" for key, _ in items}

    monkeypatch.setattr(scan, "_download_remote", fake_remote)
    result = scan._download_batch(None, [("cached", "u1"), ("fresh", "u2")])
    assert result == {"cached": b"from-disk", "fresh": b"from-drive"}
    assert remote_calls == [[("fresh", "u2")]]
    assert thumbnail_cache.read_thumbnail("fresh") == b"from-drive"


def test_start_prefetch_skips_recently_checked(monkeypatch):
    import time

    started: list[tuple[str, ...]] = []

    class FakeThread:
        def __init__(self, target, args, name, daemon):
            started.append(args[0])

        def start(self):
            pass

        def is_alive(self):
            return False

    monkeypatch.setattr(thumbnail_cache.threading, "Thread", FakeThread)
    assert thumbnail_cache.start_prefetch(["folder"])
    assert not thumbnail_cache.start_prefetch(["folder"])
    thumbnail_cache._prefetch_checked_at["folder"] = time.monotonic() - thumbnail_cache.PREFETCH_RECHECK_SECONDS - 1
    assert thumbnail_cache.start_prefetch(["folder"])
    assert len(started) == 2