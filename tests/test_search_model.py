from ui.projects import RosterPerson
from ui.search_model import MANUAL_CHOICE, person_label, player_choices, result_label, search_error

_ROSTER = (
    RosterPerson("1", "제주 SK FC", "1", "김동준"),
    RosterPerson("2", "제주 SK FC", "10", "이창민"),
)


def test_player_choices_명단_뒤에_직접_입력이_붙는다():
    choices = player_choices(_ROSTER)
    assert [choice.choice_id for choice in choices] == ["1", "2", MANUAL_CHOICE]
    assert choices[1].label == "이창민 · 제주 SK FC 10번"
    assert person_label(_ROSTER[0]) == "김동준 · 제주 SK FC 1번"


def test_player_choices_명단이_비어도_직접_입력은_있다():
    assert [choice.choice_id for choice in player_choices(())] == [MANUAL_CHOICE]


def test_result_label_명단_선수는_이름만():
    assert result_label(_ROSTER, "2", "무시됨") == "이창민"


def test_result_label_직접_입력과_없는_선수():
    assert result_label(_ROSTER, MANUAL_CHOICE, "  홍길동 ") == "홍길동"
    assert result_label(_ROSTER, "없는id", "홍길동") == "홍길동"
    assert result_label(_ROSTER, MANUAL_CHOICE, "") == ""


def test_search_error_순서대로_알려_준다():
    folder = "1AbCdEfGhIjKlMnOpQ"
    assert "선수" in search_error("", True, folder)
    assert "기준 사진" in search_error("이창민", False, folder)
    assert "폴더" in search_error("이창민", True, " ")
    assert "폴더" in search_error("이창민", True, "???")
    assert search_error("이창민", True, folder) == ""
    assert search_error("이창민", True, f"https://drive.google.com/drive/folders/{folder}") == ""
