"""네이버 포토 앨범 테스트"""

import pytest

from ui.naver_album import (
    Album,
    AlbumPhoto,
    album_id_from_url,
    find_photos_by_player_name,
    load_album,
)


_ALBUM_ID = "158371"
_ALBUM_URL = f"https://m.sports.naver.com/kfootball/photo/viewer?albumId={_ALBUM_ID}&photoId=4741296"


def test_album_id_from_url_뷰어_주소에서_앨범_번호만_꺼낸다():
    assert album_id_from_url(_ALBUM_URL) == _ALBUM_ID


def test_album_id_from_url_다른_섹션_주소도_파싱():
    url = "https://m.sports.naver.com/kbaseball/photo/viewer?albumId=999999&photoId=123"
    assert album_id_from_url(url) == "999999"


def test_album_id_from_url_앨범_번호가_없으면_오류():
    with pytest.raises(RuntimeError, match="앨범 주소를 확인하지 못했습니다"):
        album_id_from_url("https://m.sports.naver.com/kfootball/photo/")


def test_load_album_페이지네이션으로_모든_사진을_가져온다():
    seen_pages = []
    
    def fake_read_json(url: str):
        seen_pages.append(url)
        
        if "surrounding" in url:
            return {
                "code": 200,
                "success": True,
                "result": {
                    "albums": [
                        {
                            "albumId": 158371,
                            "title": "12.02. AFC 챔피언스리그 2 서울 vs 멜버른 FC",
                        }
                    ]
                }
            }
        
        if "page=1" in url:
            return {
                "code": 200,
                "success": True,
                "result": {
                    "photos": [
                        {
                            "id": 4741296,
                            "albumId": 158371,
                            "title": "[포토] 서울 야잔, 동점골",
                            "image": "https://imgnews.pstatic.net/image/001/2024/12/02/img1.jpg",
                            "officeName": "스포츠조선",
                        },
                        {
                            "id": 4741297,
                            "albumId": 158371,
                            "title": "[포토] 역전골 서울 정현우-김기동 감독, 장하다",
                            "image": "https://imgnews.pstatic.net/image/001/2024/12/02/img2.jpg",
                            "officeName": "스포츠조선",
                        },
                    ],
                    "page": 1,
                    "hasNext": True,
                    "totalCount": 67,
                }
            }
        
        if "page=2" in url:
            return {
                "code": 200,
                "success": True,
                "result": {
                    "photos": [
                        {
                            "id": 4741298,
                            "albumId": 158371,
                            "title": "[포토] 서울 김기동 감독",
                            "image": "https://imgnews.pstatic.net/image/001/2024/12/02/img3.jpg",
                            "officeName": "스포츠조선",
                        },
                    ],
                    "page": 2,
                    "hasNext": False,
                    "totalCount": 67,
                }
            }
        
        raise AssertionError(f"Unexpected URL: {url}")
    
    album = load_album(_ALBUM_URL, read_json=fake_read_json)
    
    assert album.album_id == _ALBUM_ID
    assert album.title == "12.02. AFC 챔피언스리그 2 서울 vs 멜버른 FC"
    assert len(album.photos) == 3
    assert album.photos[0].photo_id == "4741296"
    assert album.photos[0].title == "[포토] 서울 야잔, 동점골"
    assert album.photos[1].title == "[포토] 역전골 서울 정현우-김기동 감독, 장하다"
    assert album.photos[2].title == "[포토] 서울 김기동 감독"
    
    assert len([url for url in seen_pages if "page=1" in url]) == 1
    assert len([url for url in seen_pages if "page=2" in url]) == 1
    assert len([url for url in seen_pages if "page=3" in url]) == 0


def test_load_album_필수_필드가_없는_사진은_스킵():
    def fake_read_json(url: str):
        if "surrounding" in url:
            return {"code": 200, "success": True, "result": {"albums": []}}
        
        return {
            "code": 200,
            "success": True,
            "result": {
                "photos": [
                    {"id": 1, "title": "Valid", "image": "http://example.com/1.jpg"},
                    {"title": "No ID", "image": "http://example.com/2.jpg"},
                    {"id": 2, "title": "No image"},
                    {"id": 3, "image": "http://example.com/3.jpg"},
                ],
                "hasNext": False,
            }
        }
    
    album = load_album(_ALBUM_URL, read_json=fake_read_json)
    
    assert len(album.photos) == 2
    assert album.photos[0].photo_id == "1"
    assert album.photos[1].photo_id == "3"


def test_load_album_API_응답_형식이_잘못되면_오류():
    def fake_read_json(url: str):
        return {"wrong": "format"}
    
    with pytest.raises(RuntimeError, match="형식이 올바르지 않습니다"):
        load_album(_ALBUM_URL, read_json=fake_read_json)


def test_find_photos_by_player_name_이름이_캡션에_있으면_매칭():
    photos = (
        AlbumPhoto("1", "158371", "[포토] 서울 야잔, 동점골", "http://img1.jpg", "조선"),
        AlbumPhoto("2", "158371", "[포토] 역전골 서울 정현우-김기동 감독", "http://img2.jpg", "조선"),
        AlbumPhoto("3", "158371", "[포토] 멜버른 선수들", "http://img3.jpg", "조선"),
    )
    
    result = find_photos_by_player_name(photos, "야잔")
    assert len(result) == 1
    assert result[0].photo_id == "1"
    
    result = find_photos_by_player_name(photos, "정현우")
    assert len(result) == 1
    assert result[0].photo_id == "2"


def test_find_photos_by_player_name_하이픈으로_구분된_이름도_매칭():
    photos = (
        AlbumPhoto("1", "158371", "[포토] 서울 야잔-정현우 득점", "http://img1.jpg", "조선"),
    )
    
    result = find_photos_by_player_name(photos, "야잔")
    assert len(result) == 1
    
    result = find_photos_by_player_name(photos, "정현우")
    assert len(result) == 1


def test_find_photos_by_player_name_쉼표로_구분된_이름도_매칭():
    photos = (
        AlbumPhoto("1", "158371", "[포토] 야잔, 정현우 득점", "http://img1.jpg", "조선"),
    )
    
    result = find_photos_by_player_name(photos, "야잔")
    assert len(result) == 1
    
    result = find_photos_by_player_name(photos, "정현우")
    assert len(result) == 1


def test_find_photos_by_player_name_매칭되지_않으면_빈_튜플():
    photos = (
        AlbumPhoto("1", "158371", "[포토] 멜버른 선수들", "http://img1.jpg", "조선"),
    )
    
    result = find_photos_by_player_name(photos, "야잔")
    assert result == ()


def test_find_photos_by_player_name_빈_이름은_빈_튜플():
    photos = (
        AlbumPhoto("1", "158371", "[포토] 서울 야잔", "http://img1.jpg", "조선"),
    )
    
    result = find_photos_by_player_name(photos, "")
    assert result == ()
    
    result = find_photos_by_player_name(photos, "   ")
    assert result == ()
