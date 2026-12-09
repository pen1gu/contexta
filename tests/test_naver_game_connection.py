import pytest

from ui.projects import (
    RosterPerson,
    TimelineEvent,
    connect_naver_game,
    create_project,
    disconnect_naver_game,
    load_projects,
)

_GAME_A = "https://m.sports.naver.com/game/202612050426223/preview"
_GAME_B = "https://m.sports.naver.com/game/202612060426999/preview"
_TIMELINE_A = (TimelineEvent("1_1", "12", "1", "골", "GL"),)
_TIMELINE_B = (TimelineEvent("2_5", "70", "2", "경고", "YC"),)
_ROSTER_A = (RosterPerson("10", "수원", "10", "김선수"),)
_ROSTER_B = (RosterPerson("20", "경남", "7", "박선수"),)


def test_connect_naver_game_링크와_타임라인_명단을_저장하고_빈_경기_정보를_채운다(tmp_path):
    path = tmp_path / "projects.json"
    created = create_project("수원 경남", "soccer", path=path)
    saved = connect_naver_game(
        created.project_id,
        _GAME_A,
        _TIMELINE_A,
        ("1_1",),
        _ROSTER_A,
        event_title="수원삼성 vs 경남FC",
        event_date="2026-12-05",
        path=path,
    )
    assert saved.naver_game_url == _GAME_A
    assert saved.event_title == "수원삼성 vs 경남FC"
    assert saved.event_date == "2026-12-05"
    assert saved.timeline == _TIMELINE_A
    assert saved.highlight_ids == ("1_1",)
    assert saved.roster == _ROSTER_A
    assert load_projects(path=path)[0] == saved


def test_connect_naver_game_이미_적은_경기_제목과_날짜는_덮어쓰지_않는다(tmp_path):
    path = tmp_path / "projects.json"
    created = create_project("봄 리그", "soccer", event_title="직접 적은 제목", event_date="2026-11-01", path=path)
    saved = connect_naver_game(
        created.project_id,
        _GAME_A,
        _TIMELINE_A,
        (),
        _ROSTER_A,
        event_title="네이버 제목",
        event_date="2026-12-05",
        path=path,
    )
    assert saved.event_title == "직접 적은 제목"
    assert saved.event_date == "2026-11-01"


def test_connect_naver_game_같은_경기는_있던_타임라인을_남기고_다른_경기는_바꾼다(tmp_path):
    path = tmp_path / "projects.json"
    created = create_project("봄 리그", "soccer", naver_game_url=_GAME_A, path=path)
    connect_naver_game(created.project_id, _GAME_A, _TIMELINE_A, ("1_1",), _ROSTER_A, path=path)
    same = connect_naver_game(created.project_id, _GAME_A + "?tab=relay", (), (), _ROSTER_A, path=path)
    assert same.timeline == _TIMELINE_A
    assert same.highlight_ids == ("1_1",)
    other = connect_naver_game(created.project_id, _GAME_B, _TIMELINE_B, ("2_5",), _ROSTER_B, path=path)
    assert other.naver_game_url == _GAME_B
    assert other.timeline == _TIMELINE_B
    assert other.highlight_ids == ("2_5",)
    assert other.roster == _ROSTER_B


def test_connect_naver_game_직접_추가한_선수는_남긴다(tmp_path):
    from ui.projects import add_roster_person

    path = tmp_path / "projects.json"
    created = create_project("봄 리그", "soccer", path=path)
    add_roster_person(created.project_id, "수원", "99", "추가선수", path=path)
    saved = connect_naver_game(created.project_id, _GAME_A, _TIMELINE_A, (), _ROSTER_A, path=path)
    assert [person.name for person in saved.roster] == ["김선수", "추가선수"]


def test_connect_naver_game_이상한_링크는_저장하지_않고_거부(tmp_path):
    path = tmp_path / "projects.json"
    created = create_project("봄 리그", "soccer", path=path)
    with pytest.raises(RuntimeError, match="네이버 경기 주소"):
        connect_naver_game(created.project_id, "https://naver.com", _TIMELINE_A, (), _ROSTER_A, path=path)
    with pytest.raises(RuntimeError, match="네이버 경기 주소"):
        connect_naver_game(created.project_id, "", _TIMELINE_A, (), _ROSTER_A, path=path)
    assert load_projects(path=path)[0].naver_game_url == ""


def test_connect_naver_game_없는_프로젝트는_오류(tmp_path):
    with pytest.raises(RuntimeError, match="프로젝트를 찾지 못했습니다"):
        connect_naver_game("없는id", _GAME_A, _TIMELINE_A, (), _ROSTER_A, path=tmp_path / "p.json")


def test_disconnect_naver_game_링크만_지우고_나머지는_남긴다(tmp_path):
    path = tmp_path / "projects.json"
    created = create_project("봄 리그", "soccer", path=path)
    connect_naver_game(
        created.project_id,
        _GAME_A,
        _TIMELINE_A,
        ("1_1",),
        _ROSTER_A,
        event_title="수원삼성 vs 경남FC",
        event_date="2026-12-05",
        path=path,
    )
    saved = disconnect_naver_game(created.project_id, path=path)
    assert saved.naver_game_url == ""
    assert saved.timeline == _TIMELINE_A
    assert saved.roster == _ROSTER_A
    assert saved.event_title == "수원삼성 vs 경남FC"
    assert saved.event_date == "2026-12-05"
