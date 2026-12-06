"""Drive URL 파싱 테스트."""

import pytest

from contexta.drive import parse_folder_id


def test_parse_folder_id_일반_폴더_url():
    url = "https://drive.google.com/drive/folders/1a2b3c4d5e6f"
    assert parse_folder_id(url) == "1a2b3c4d5e6f"


def test_parse_folder_id_사용자_번호가_있는_url():
    url = "https://drive.google.com/drive/u/0/folders/1a2b3c4d5e6f"
    assert parse_folder_id(url) == "1a2b3c4d5e6f"


def test_parse_folder_id_open_파라미터_형식():
    url = "https://drive.google.com/open?id=1a2b3c4d5e6f"
    assert parse_folder_id(url) == "1a2b3c4d5e6f"


def test_parse_folder_id_긴_url_중간에서_추출():
    url = "https://drive.google.com/drive/folders/1a2b3c4d5e6f?usp=sharing"
    assert parse_folder_id(url) == "1a2b3c4d5e6f"


def test_parse_folder_id_id만_입력하면_그대로_반환():
    folder_id = "1a2b3c4d5e6f"
    assert parse_folder_id(folder_id) == "1a2b3c4d5e6f"


def test_parse_folder_id_빈_문자열():
    assert parse_folder_id("") == ""
    assert parse_folder_id("   ") == ""


def test_parse_folder_id_url이_아닌_임의_텍스트는_그대로_반환():
    text = "my_custom_folder_name"
    assert parse_folder_id(text) == "my_custom_folder_name"


def test_parse_folder_id_하이픈과_언더스코어가_있는_id():
    folder_id = "abc-123_XYZ"
    assert parse_folder_id(folder_id) == "abc-123_XYZ"
