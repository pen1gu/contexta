import pytest

from ui.projects import create_project, load_projects


def test_save_roster_명단과_선택을_바꾸고_사라진_선택은_뺀다(tmp_path):
    from ui.projects import RosterPerson, save_roster

    path = tmp_path / "projects.json"
    created = create_project("봄 리그", "soccer", event_title="결승", path=path)
    people = (RosterPerson("1", "A팀", "1", "김동준"), RosterPerson("2", "A팀", "2", "박지호"))
    saved = save_roster(created.project_id, people, ("1", "없는사람"), path=path)
    assert saved.roster == people
    assert saved.selected_people == ("1",)
    assert saved.event_title == "결승"
    assert load_projects(path=path)[0].roster == people


def test_update_event_info_넘긴_값만_바꾼다(tmp_path):
    from ui.projects import update_event_info

    path = tmp_path / "projects.json"
    created = create_project("봄 리그", "soccer", event_title="원래 제목", path=path)
    changed = update_event_info(
        created.project_id,
        event_date="2026-12-05",
        naver_game_url="https://m.sports.naver.com/game/202612050426223/preview",
        path=path,
    )
    assert changed.event_title == "원래 제목"
    assert changed.event_date == "2026-12-05"
    assert changed.naver_game_url.endswith("/preview")
    with pytest.raises(RuntimeError, match="경기 날짜"):
        update_event_info(created.project_id, event_date="어제", path=path)
    with pytest.raises(RuntimeError, match="80자"):
        update_event_info(created.project_id, event_title="가" * 81, path=path)
