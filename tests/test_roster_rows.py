import pytest

from ui.projects import RosterPerson
from ui.roster_rows import roster_from_rows, roster_rows


def _ids():
    counter = iter(range(1, 100))
    return lambda: f"manual:t{next(counter)}"


def test_roster_rows_선택을_표시한다():
    roster = (
        RosterPerson("1", "제주 SK FC", "1", "김동준"),
        RosterPerson("2", "제주 SK FC", "10", "이창민"),
    )
    rows = roster_rows(roster, ("2",))
    assert rows[0] == {"person_id": "1", "team": "제주 SK FC", "number": "1", "name": "김동준", "selected": False}
    assert rows[1]["selected"] is True


def test_roster_from_rows_기존_아이디를_지킨다():
    rows = [{"person_id": "1", "team": " 제주 ", "number": "1", "name": "김동준", "selected": True}]
    people, selected = roster_from_rows(rows, new_id=_ids())
    assert people == (RosterPerson("1", "제주", "1", "김동준"),)
    assert selected == ("1",)


def test_roster_from_rows_새_줄은_새_아이디():
    rows = [
        {"person_id": None, "team": "A팀", "number": 7, "name": "박지호", "selected": False},
        {"person_id": float("nan"), "team": "A팀", "number": 8.0, "name": "최하늘", "selected": True},
    ]
    people, selected = roster_from_rows(rows, new_id=_ids())
    assert [person.person_id for person in people] == ["manual:t1", "manual:t2"]
    assert [person.number for person in people] == ["7", "8"]
    assert selected == ("manual:t2",)


def test_roster_from_rows_빈_줄은_건너뛴다():
    rows = [
        {"person_id": None, "team": "", "number": None, "name": " ", "selected": False},
        {"person_id": "1", "team": "A팀", "number": "1", "name": "김동준", "selected": False},
    ]
    people, _ = roster_from_rows(rows, new_id=_ids())
    assert len(people) == 1


def test_roster_from_rows_덜_채운_줄은_오류():
    rows = [
        {"person_id": "1", "team": "A팀", "number": "1", "name": "김동준", "selected": False},
        {"person_id": None, "team": "A팀", "number": "", "name": "박지호", "selected": False},
    ]
    with pytest.raises(RuntimeError, match="2번째 줄"):
        roster_from_rows(rows, new_id=_ids())


def test_roster_from_rows_겹치는_아이디는_새로_받는다():
    rows = [
        {"person_id": "1", "team": "A팀", "number": "1", "name": "김동준", "selected": False},
        {"person_id": "1", "team": "A팀", "number": "2", "name": "박지호", "selected": False},
    ]
    people, _ = roster_from_rows(rows, new_id=_ids())
    assert [person.person_id for person in people] == ["1", "manual:t1"]
