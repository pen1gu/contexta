import pytest

from ui.wizard import Draft, folder_error, folder_id_from_input, name_error, step_error


def test_name_error_빈_이름과_길이와_중복():
    assert name_error("") == "프로젝트 이름을 입력해 주세요."
    assert name_error("   ") == "프로젝트 이름을 입력해 주세요."
    assert "60자 이내" in name_error("가" * 61)
    assert name_error("가" * 60) == ""
    assert "이미 있습니다" in name_error("봄 리그", ("봄 리그",))
    assert name_error(" 가을 리그 ", ("봄 리그",)) == ""


def test_folder_id_from_input_주소와_아이디를_모두_받는다():
    folder_id = "1AbCdEfGhIjKlMnOpQ"
    assert folder_id_from_input(f"https://drive.google.com/drive/folders/{folder_id}") == folder_id
    assert folder_id_from_input(f"https://drive.google.com/drive/u/0/folders/{folder_id}?usp=sharing") == folder_id
    assert folder_id_from_input(f"https://drive.google.com/open?id={folder_id}") == folder_id
    assert folder_id_from_input(f"  {folder_id}  ") == folder_id


def test_folder_id_from_input_빈_값은_빈_문자열():
    assert folder_id_from_input("") == ""
    assert folder_id_from_input("   ") == ""


def test_folder_id_from_input_이상한_값은_오류():
    with pytest.raises(ValueError, match="폴더 ID"):
        folder_id_from_input("https://example.com/not-drive")
    with pytest.raises(ValueError, match="폴더 ID"):
        folder_id_from_input("짧음")


def test_folder_error_문구():
    assert folder_error("") == ""
    assert folder_error("???") != ""


def test_step_error_단계별():
    draft = Draft()
    assert step_error(draft, 0) == "프로젝트 이름을 입력해 주세요."
    draft.name = "봄 리그"
    assert step_error(draft, 0) == ""
    assert "이미 있습니다" in step_error(draft, 0, ("봄 리그",))
    assert step_error(draft, 1) == "종목을 선택해 주세요."
    draft.sport_id = "soccer"
    assert step_error(draft, 1) == ""
    assert step_error(draft, 2) == ""
    draft.folder_input = "???"
    assert step_error(draft, 2) != ""
