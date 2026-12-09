import pytest

from ui.naver_album import Album, AlbumPhoto
from ui.naver_photo_import import (
    GameSummary,
    album_title_matches,
    download_photo,
    existing_photo_ids,
    find_game_album,
    import_album_photos,
    load_game_album,
    load_game_summary,
    photo_description,
    photo_file_name,
)

_GAME = GameSummary("kfootball", "2026-11-21", ("수원",), ("경남",))
_GAME_URL = "https://m.sports.naver.com/game/202611210220257/record"


def _photo(photo_id, title="[포토] 수원 이정효 감독", office="풋볼리스트"):
    return AlbumPhoto(photo_id, "158309", title, f"https://imgnews.pstatic.net/{photo_id}.jpg", office)


def _list_page(albums, total=3):
    return {"result": {"albums": albums, "totalAlbumPageCount": total, "section": "kfootball"}}


def _album_row(album_id, title, count=10, created="2026-11-21T14:06:18"):
    return {"id": album_id, "title": title, "photoCount": count, "photoList": [{"createTime": created}]}


def test_album_title_matches_날짜와_두_팀이_맞아야_한다():
    assert album_title_matches("11.21. K리그2 수원 vs 경남", _GAME)
    assert album_title_matches("11.21. K리그2 경남 vs 수원", _GAME)
    assert not album_title_matches("11.22. K리그2 수원 vs 경남", _GAME)
    assert not album_title_matches("11.21. K리그1 광주 vs 부천", _GAME)
    assert not album_title_matches("12.21. K리그2 수원 vs 경남", _GAME)


def test_album_title_matches_한_자리_월과_두_자리_일을_맞춘다():
    game = GameSummary("kfootball", "2026-03-01", ("전북",), ("부천",))
    assert album_title_matches("3.01. K리그1 전북 vs 부천", game)
    assert not album_title_matches("3.1. K리그1 전북 vs 부천", game)


def test_find_game_album_다음_쪽까지_찾아본다():
    pages = {
        1: _list_page([_album_row(1, "11.22. K리그1 광주 vs 부천")]),
        2: _list_page([_album_row(158309, "11.21. K리그2 수원 vs 경남", 158)]),
    }
    requested = []

    def fake(url):
        requested.append(url)
        return pages[int(url.split("page=")[1].split("&")[0])]

    assert find_game_album(_GAME, read_json=fake) == ("158309", "11.21. K리그2 수원 vs 경남", 158)
    assert len(requested) == 2
    assert "section=kfootball" in requested[0]


def test_find_game_album_다른_해_사진이면_건너뛴다():
    pages = {1: _list_page([_album_row(5, "11.21. K리그2 수원 vs 경남", created="2025-11-21T14:00:00")], total=1)}
    with pytest.raises(RuntimeError, match="앨범을 찾지 못했습니다"):
        find_game_album(_GAME, read_json=lambda url: pages[1])


def test_find_game_album_없으면_한국어_오류():
    with pytest.raises(RuntimeError, match="2026-11-21 경기 앨범을 찾지 못했습니다"):
        find_game_album(_GAME, read_json=lambda url: _list_page([], total=1))


def test_load_game_summary_경기일과_팀이름을_읽는다():
    payload = {
        "result": {
            "game": {
                "upperCategoryId": "kfootball",
                "gameDate": "2026-11-21",
                "homeTeamShortName": "수원",
                "homeTeamName": "수원",
                "awayTeamShortName": "경남",
                "awayTeamName": "경남",
            }
        }
    }
    summary = load_game_summary(_GAME_URL, read_json=lambda url: payload)
    assert summary == _GAME
    with pytest.raises(RuntimeError, match="형식"):
        load_game_summary(_GAME_URL, read_json=lambda url: {})


def test_load_game_album_경기에서_앨범_사진까지_읽는다():
    game_payload = {
        "result": {
            "game": {
                "upperCategoryId": "kfootball",
                "gameDate": "2026-11-21",
                "homeTeamShortName": "수원",
                "awayTeamShortName": "경남",
            }
        }
    }

    def fake(url):
        if "/schedule/games/" in url:
            return game_payload
        if "section=kfootball" in url:
            return _list_page([_album_row(158309, "11.21. K리그2 수원 vs 경남", 1)], total=1)
        if "/158309/photos" in url:
            return {
                "result": {
                    "photos": [{"id": 4739108, "title": "[포토] 감독", "image": "https://imgnews.pstatic.net/a.jpg"}],
                    "hasNext": False,
                }
            }
        raise RuntimeError("예상하지 못한 요청")

    album = load_game_album(_GAME_URL, read_json=fake)
    assert album.album_id == "158309"
    assert album.title == "11.21. K리그2 수원 vs 경남"
    assert [photo.photo_id for photo in album.photos] == ["4739108"]


def test_photo_file_name_사진번호와_정리한_캡션():
    assert photo_file_name(_photo("4739108")) == "4739108_수원 이정효 감독.jpg"
    assert photo_file_name(_photo("1", title='[포토] a/b:c*d?"e<f>g|h')) == "1_a b c d e f g h.jpg"
    assert photo_file_name(_photo("2", title="")) == "2.jpg"
    assert photo_file_name(_photo("3", title="가" * 100), ".png") == "3_" + "가" * 60 + ".png"


def test_photo_description_캡션_출처_앨범():
    text = photo_description(_photo("1"), "11.21. K리그2 수원 vs 경남")
    assert text.splitlines() == ["[포토] 수원 이정효 감독", "출처: 풋볼리스트 (네이버 스포츠)", "앨범: 11.21. K리그2 수원 vs 경남"]


class _Response:
    def __init__(self, status=200, content=b"img", content_type="image/jpeg"):
        self.status_code = status
        self.content = content
        self.headers = {"content-type": content_type}


def test_download_photo_바이트와_확장자():
    seen = {}

    def get(url, headers, timeout):
        seen["url"] = url
        seen["referer"] = headers["Referer"]
        return _Response(content=b"abc", content_type="image/png")

    assert download_photo(_photo("1"), get=get) == (b"abc", ".png")
    assert seen["url"].endswith("/1.jpg")
    assert seen["referer"] == "https://m.sports.naver.com/"


def test_download_photo_실패는_한국어_오류():
    with pytest.raises(RuntimeError, match="HTTP 404"):
        download_photo(_photo("1"), get=lambda url, headers, timeout: _Response(status=404))
    with pytest.raises(RuntimeError, match="비어"):
        download_photo(_photo("1"), get=lambda url, headers, timeout: _Response(content=b""))


class _FakeService:
    """폴더 찾기, 파일 목록만 흉내 낸다. 업로드는 주입한 함수가 맡는다."""

    def __init__(self, existing_files=None, folder_exists=True):
        self.existing_files = existing_files or []
        self.folder_exists = folder_exists
        self.created_folders = []
        self._mode = None

    def files(self):
        return self

    def list(self, q, pageSize, fields, pageToken=None):
        self._mode = "folder" if "mimeType = 'application/vnd.google-apps.folder'" in q else "files"
        return self

    def create(self, body, fields):
        self.created_folders.append(body)
        self._mode = "create"
        return self

    def execute(self):
        if self._mode == "create":
            return {"id": "new-folder"}
        if self._mode == "folder":
            return {"files": [{"id": "sub-folder", "name": "네이버 스포츠 사진"}] if self.folder_exists else []}
        return {"files": self.existing_files}


def test_existing_photo_ids_앱_속성과_이름_앞_번호를_모두_본다():
    service = _FakeService(
        existing_files=[
            {"name": "x.jpg", "appProperties": {"naverPhotoId": "10"}},
            {"name": "11_감독.jpg"},
            {"name": "직접찍은사진.jpg"},
        ]
    )
    assert existing_photo_ids(service, "f") == {"10", "11"}


def test_import_album_photos_새_사진만_올리고_진행률과_결과를_돌려준다():
    album = Album("158309", "11.21. K리그2 수원 vs 경남", (_photo("1"), _photo("2"), _photo("3")))
    service = _FakeService(existing_files=[{"name": "2_수원 이정효 감독.jpg"}])
    uploads = []
    steps = []

    def upload(svc, folder_id, name, content, description, props):
        uploads.append((folder_id, name, content, description, props))
        return "file-id"

    result = import_album_photos(
        service,
        "parent",
        album,
        download=lambda photo: (photo.photo_id.encode(), ".jpg"),
        upload=upload,
        progress=lambda done, total: steps.append((done, total)),
    )
    assert (result.folder_id, result.uploaded, result.skipped, result.failed) == ("sub-folder", 2, 1, ())
    assert sorted(item[1] for item in uploads) == ["1_수원 이정효 감독.jpg", "3_수원 이정효 감독.jpg"]
    assert all(item[0] == "sub-folder" for item in uploads)
    assert {item[4]["naverPhotoId"] for item in uploads} == {"1", "3"}
    assert uploads[0][3].startswith("[포토] 수원 이정효 감독")
    assert steps[0] == (1, 3)
    assert steps[-1] == (3, 3)


def test_import_album_photos_폴더가_없으면_만든다():
    service = _FakeService(folder_exists=False)
    result = import_album_photos(
        service,
        "parent",
        Album("1", "t", (_photo("1"),)),
        download=lambda photo: (b"x", ".jpg"),
        upload=lambda *args: "id",
    )
    assert result.folder_id == "new-folder"
    assert service.created_folders[0]["name"] == "네이버 스포츠 사진"
    assert service.created_folders[0]["parents"] == ["parent"]


def test_import_album_photos_한_장_실패해도_계속하고_실패를_알린다():
    album = Album("1", "t", (_photo("1"), _photo("2"), _photo("3")))

    def download(photo):
        if photo.photo_id == "2":
            raise RuntimeError("사진을 받지 못했습니다: HTTP 500")
        return b"x", ".jpg"

    result = import_album_photos(
        _FakeService(), "parent", album, download=download, upload=lambda *args: "id"
    )
    assert result.uploaded == 2
    assert len(result.failed) == 1
    assert result.failed[0].startswith("2: ")


def test_import_album_photos_다시_돌리면_이미_올린_사진은_건너뛴다():
    album = Album("1", "t", (_photo("1"), _photo("2")))
    service = _FakeService(existing_files=[{"name": "a.jpg", "appProperties": {"naverPhotoId": "1"}}, {"name": "2_수원.jpg"}])
    uploads = []
    result = import_album_photos(
        service, "parent", album, download=lambda photo: (b"x", ".jpg"), upload=lambda *args: uploads.append(args)
    )
    assert (result.uploaded, result.skipped) == (0, 2)
    assert uploads == []


def test_upload_photo_이름_설명_앱속성을_넣어_만든다():
    from ui.naver_photo_import import upload_photo

    seen = {}

    class Service:
        def files(self):
            return self

        def create(self, body, media_body, fields):
            seen["body"] = body
            seen["mime"] = media_body.mimetype()
            return self

        def execute(self):
            return {"id": "file-1"}

    file_id = upload_photo(Service(), "folder", "1_감독.png", b"x", "설명", {"naverPhotoId": "1"})
    assert file_id == "file-1"
    assert seen["body"] == {
        "name": "1_감독.png",
        "parents": ["folder"],
        "description": "설명",
        "appProperties": {"naverPhotoId": "1"},
    }
    assert seen["mime"] == "image/png"
