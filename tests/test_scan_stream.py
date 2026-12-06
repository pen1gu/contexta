from types import SimpleNamespace

from contexta import scan


def _files():
    return [
        {"id": "a", "name": "a.jpg", "mimeType": "image/jpeg", "thumbnailLink": "u/a=s220", "md5Checksum": "1"},
        {"id": "b", "name": "b.jpg", "mimeType": "image/jpeg", "thumbnailLink": "u/b=s220", "md5Checksum": "2"},
    ]


def _patch(monkeypatch, tmp_path):
    monkeypatch.setattr(scan, "CACHE_PATH", tmp_path / "embeddings.json")
    monkeypatch.setattr(scan, "list_image_files", lambda service, folder_id: _files())
    monkeypatch.setattr(scan, "cosine_threshold", lambda: 0.5)
    monkeypatch.setattr(
        scan, "_download_batch", lambda credentials, items: {key: b"img-" + key.encode() for key, _ in items}
    )
    monkeypatch.setattr(
        scan, "extract_embeddings", lambda payload: [[1.0]] if payload.endswith(b"a") else [[0.0]]
    )
    monkeypatch.setattr(scan, "matches_target", lambda reference, embeddings, threshold: embeddings == [[1.0]])


def _reference():
    return SimpleNamespace(embedding=[1.0], used_largest_of_many=False)


def test_scan_folder_매칭이_나올_때마다_on_match가_불린다(monkeypatch, tmp_path):
    _patch(monkeypatch, tmp_path)
    seen = []
    result = scan.scan_folder(None, None, "folder", _reference(), lambda done, total: None, on_match=seen.append)
    assert [match.filename for match in seen] == ["a.jpg"]
    assert seen[0].content == b"img-a"
    assert result.matches == seen
    assert result.matched_count == 1


def test_scan_folder_캐시된_매칭도_바로_내보낸다(monkeypatch, tmp_path):
    _patch(monkeypatch, tmp_path)
    scan.scan_folder(None, None, "folder", _reference(), lambda done, total: None)
    seen = []
    result = scan.scan_folder(None, None, "folder", _reference(), lambda done, total: None, on_match=seen.append)
    assert [match.filename for match in seen] == ["a.jpg"]
    assert result.matches == seen
    assert result.error_count == 0


def test_scan_folder_on_match가_없으면_이전과_같다(monkeypatch, tmp_path):
    _patch(monkeypatch, tmp_path)
    result = scan.scan_folder(None, None, "folder", _reference(), lambda done, total: None)
    assert [match.filename for match in result.matches] == ["a.jpg"]
    assert result.mismatched_count == 1
