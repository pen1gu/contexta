import json

import pytest

from ui.projects import (
    RosterPerson,
    TimelineEvent,
    add_roster_person,
    create_project,
    delete_project,
    load_projects,
    save_imported_game,
    update_selection,
)


def test_load_projects_파일이_없으면_빈_튜플(tmp_path):
    assert load_projects(path=tmp_path / "projects.json") == ()


def test_create_project_저장하면_이름과_종목과_빈_선택이_남는다(tmp_path):
    path = tmp_path / "projects.json"
    created = create_project("봄 리그", "soccer", path=path)
    loaded = load_projects(path=path)
    assert loaded == (created,)
    assert loaded[0].name == "봄 리그"
    assert loaded[0].sport_id == "soccer"
    assert loaded[0].highlight_ids == ()
    assert loaded[0].selected_people == ()
    assert loaded[0].timeline == ()
    assert loaded[0].roster == ()


def test_update_selection_다시_읽으면_선택이_남는다(tmp_path):
    path = tmp_path / "projects.json"
    created = create_project("봄 리그", "soccer", path=path)
    other = create_project("가을 리그", "basketball", path=path)
    update_selection(
        created.project_id,
        ["soccer_kickoff", "soccer_first_goal"],
        ["soccer_kim_minjun"],
        path=path,
    )
    loaded = load_projects(path=path)
    assert loaded[0].project_id == created.project_id
    assert loaded[0].name == "봄 리그"
    assert loaded[0].sport_id == "soccer"
    assert loaded[0].highlight_ids == ("soccer_kickoff", "soccer_first_goal")
    assert loaded[0].selected_people == ("soccer_kim_minjun",)
    assert loaded[1] == other


def test_delete_project_삭제하면_목록에_없다(tmp_path):
    path = tmp_path / "projects.json"
    created = create_project("봄 리그", "soccer", path=path)
    delete_project(created.project_id, path=path)
    assert load_projects(path=path) == ()


def test_load_projects_손상된_json이면_오류(tmp_path):
    path = tmp_path / "projects.json"
    path.write_text("{", encoding="utf-8")
    with pytest.raises(RuntimeError, match="읽지 못했습니다"):
        load_projects(path=path)


def test_load_projects_타임라인과_명단을_다시_읽는다(tmp_path):
    path = tmp_path / "projects.json"
    created = create_project("봄 리그", "soccer", path=path)
    event = TimelineEvent("67", "+3", "2", "제주SK FC - 네게바 오프사이드", "OS")
    person = RosterPerson("20160156", "제주 SK FC", "1", "김동준")
    save_imported_game(created.project_id, [event], ["67"], [person], path=path)
    loaded = load_projects(path=path)
    assert loaded[0].timeline == (event,)
    assert loaded[0].roster == (person,)
    assert loaded[0].highlight_ids == ("67",)
    assert loaded[0].selected_people == ()
    assert loaded[0].name == "봄 리그"
    assert loaded[0].sport_id == "soccer"


def test_load_projects_타임라인과_명단_키가_없으면_빈_튜플(tmp_path):
    path = tmp_path / "projects.json"
    path.write_text(
        json.dumps(
            {
                "projects": [
                    {
                        "project_id": "p1",
                        "name": "봄 리그",
                        "sport_id": "soccer",
                        "highlight_ids": ["soccer_kickoff"],
                        "selected_people": ["soccer_kim_minjun"],
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    loaded = load_projects(path=path)
    assert loaded[0].project_id == "p1"
    assert loaded[0].timeline == ()
    assert loaded[0].roster == ()
    assert loaded[0].highlight_ids == ("soccer_kickoff",)
    assert loaded[0].selected_people == ("soccer_kim_minjun",)


def test_load_projects_타임라인_값이_깨지면_형식_오류(tmp_path):
    path = tmp_path / "projects.json"
    path.write_text(
        json.dumps(
            {
                "projects": [
                    {
                        "project_id": "p1",
                        "name": "봄 리그",
                        "sport_id": "soccer",
                        "highlight_ids": [],
                        "selected_people": [],
                        "timeline": {"event_id": "1"},
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(RuntimeError, match="형식이 올바르지 않습니다"):
        load_projects(path=path)


def test_load_projects_명단_값이_깨지면_형식_오류(tmp_path):
    path = tmp_path / "projects.json"
    path.write_text(
        json.dumps(
            {
                "projects": [
                    {
                        "project_id": "p1",
                        "name": "봄 리그",
                        "sport_id": "soccer",
                        "highlight_ids": [],
                        "selected_people": [],
                        "roster": [
                            {
                                "person_id": "20160156",
                                "team": "제주 SK FC",
                                "number": 1,
                                "name": "김동준",
                            }
                        ],
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(RuntimeError, match="형식이 올바르지 않습니다"):
        load_projects(path=path)


def test_update_selection_선택만_바꿔도_타임라인과_명단은_남는다(tmp_path):
    path = tmp_path / "projects.json"
    created = create_project("봄 리그", "soccer", path=path)
    event = TimelineEvent("67", "+3", "2", "제주SK FC - 네게바 오프사이드", "OS")
    person = RosterPerson("20160156", "제주 SK FC", "1", "김동준")
    save_imported_game(created.project_id, [event], ["67"], [person], path=path)
    update_selection(created.project_id, [], ["20160156"], path=path)
    loaded = load_projects(path=path)[0]
    assert loaded.timeline == (event,)
    assert loaded.roster == (person,)
    assert loaded.highlight_ids == ()
    assert loaded.selected_people == ("20160156",)


def test_save_imported_game_가져온_선택을_덮고_직접_추가한_선수는_남긴다(tmp_path):
    path = tmp_path / "projects.json"
    created = create_project("봄 리그", "soccer", path=path)
    other = create_project("가을 리그", "basketball", path=path)
    old = RosterPerson("999", "옛팀", "9", "옛선수")
    save_imported_game(
        created.project_id,
        [TimelineEvent("1", "1'", "1", "시작", "ST")],
        ["dummy"],
        [old],
        path=path,
    )
    added = add_roster_person(created.project_id, "제주 SK FC", "99", "직접", path=path)
    manual = added.roster[-1]
    update_selection(created.project_id, ["dummy"], [manual.person_id, "999"], path=path)
    duplicate = RosterPerson("20160156", "제주 SK FC", "1", "김동준")
    goal = TimelineEvent("30", "46'", "2", "제주SK FC - 네게바 골", "GL")
    save_imported_game(
        created.project_id,
        [goal],
        ["30"],
        [duplicate, duplicate],
        path=path,
    )
    loaded = load_projects(path=path)
    assert loaded[0].timeline == (goal,)
    assert loaded[0].highlight_ids == ("30",)
    assert loaded[0].roster == (duplicate, manual)
    assert manual.person_id.startswith("manual:")
    assert loaded[0].selected_people == (manual.person_id, "999")
    assert loaded[0].name == "봄 리그"
    assert loaded[1] == other


def test_add_roster_person_값이_비면_저장하지_않는다(tmp_path):
    path = tmp_path / "projects.json"
    created = create_project("봄 리그", "soccer", path=path)
    with pytest.raises(RuntimeError, match="입력해 주세요"):
        add_roster_person(created.project_id, " ", "1", "김동준", path=path)
    assert load_projects(path=path)[0].roster == ()
