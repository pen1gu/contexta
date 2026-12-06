import json
from datetime import datetime, timedelta, timezone

import pytest

from ui.projects import (
    create_project,
    load_projects,
    touch_project,
    update_selection,
    add_roster_person,
)
from ui.time_labels import date_label, relative_label


def test_create_project_생성_시각과_경기_정보가_저장된다(tmp_path):
    path = tmp_path / "projects.json"
    created = create_project(
        "봄 리그", "soccer", event_title="  제주 vs 울산  ", event_date="2026-12-06", path=path
    )
    assert created.event_title == "제주 vs 울산"
    assert created.event_date == "2026-12-06"
    assert created.created_at != ""
    assert created.updated_at == created.created_at
    assert load_projects(path=path) == (created,)


def test_create_project_경기_정보는_비워도_된다(tmp_path):
    created = create_project("봄 리그", "soccer", path=tmp_path / "projects.json")
    assert created.event_title == ""
    assert created.event_date == ""


def test_create_project_경기_제목_80자_초과는_거부(tmp_path):
    with pytest.raises(RuntimeError, match="80자 이내"):
        create_project("봄 리그", "soccer", event_title="가" * 81, path=tmp_path / "p.json")


def test_create_project_경기_날짜_형식이_틀리면_거부(tmp_path):
    with pytest.raises(RuntimeError, match="경기 날짜"):
        create_project("봄 리그", "soccer", event_date="12/06", path=tmp_path / "p.json")


def test_load_projects_옛_파일은_새_필드를_빈_문자열로_읽는다(tmp_path):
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
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    loaded = load_projects(path=path)
    assert loaded[0].created_at == ""
    assert loaded[0].updated_at == ""
    assert loaded[0].event_title == ""
    assert loaded[0].event_date == ""


def test_load_projects_새_필드가_문자열이_아니면_오류(tmp_path):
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
                        "event_title": 3,
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(RuntimeError, match="형식이 올바르지 않습니다"):
        load_projects(path=path)


def test_touch_project_마지막_작업_시각만_바뀐다(tmp_path):
    path = tmp_path / "projects.json"
    created = create_project("봄 리그", "soccer", event_title="결승", path=path)
    older = created.__class__(**{**created.__dict__, "updated_at": "2020-01-01T00:00:00+09:00"})
    path.write_text(
        json.dumps({"projects": [{**_as_item(older)}]}),
        encoding="utf-8",
    )
    touched = touch_project(created.project_id, path=path)
    assert touched.updated_at != "2020-01-01T00:00:00+09:00"
    assert touched.created_at == created.created_at
    assert touched.event_title == "결승"


def test_update_selection과_명단_추가는_새_필드를_지킨다(tmp_path):
    path = tmp_path / "projects.json"
    created = create_project(
        "봄 리그", "soccer", event_title="결승", event_date="2026-12-06", path=path
    )
    update_selection(created.project_id, ["a"], [], path=path)
    after = add_roster_person(created.project_id, "A팀", "7", "김민준", path=path)
    assert after.event_title == "결승"
    assert after.event_date == "2026-12-06"
    assert after.created_at == created.created_at
    assert after.highlight_ids == ("a",)


def _as_item(project):
    return {
        "project_id": project.project_id,
        "name": project.name,
        "sport_id": project.sport_id,
        "highlight_ids": [],
        "selected_people": [],
        "created_at": project.created_at,
        "updated_at": project.updated_at,
        "event_title": project.event_title,
        "event_date": project.event_date,
    }


_NOW = datetime(2026, 12, 6, 12, 0, 0, tzinfo=timezone(timedelta(hours=9)))


def _ago(**delta):
    return (_NOW - timedelta(**delta)).isoformat()


def test_relative_label_구간별_문구():
    assert relative_label(_ago(seconds=10), now=_NOW) == "방금 전"
    assert relative_label(_ago(minutes=5), now=_NOW) == "5분 전"
    assert relative_label(_ago(hours=3), now=_NOW) == "3시간 전"
    assert relative_label(_ago(days=1, hours=1), now=_NOW) == "어제"
    assert relative_label(_ago(days=3), now=_NOW) == "3일 전"
    assert relative_label(_ago(days=10), now=_NOW) == "2026.11.26"


def test_relative_label_없거나_깨진_값은_대시():
    assert relative_label("", now=_NOW) == "—"
    assert relative_label("어제쯤", now=_NOW) == "—"


def test_date_label_모양():
    assert date_label("2026-12-06") == "2026.12.06"
    assert date_label("2026-12-06T10:00:00+09:00") == "2026.12.06"
    assert date_label("") == "—"
    assert date_label("abc") == "—"


def test_create_project_드라이브_폴더와_네이버_링크가_저장된다(tmp_path):
    path = tmp_path / "projects.json"
    created = create_project(
        "봄 리그",
        "soccer",
        source_folder_id="1AbCdEfGhIjKlMnOpQ",
        naver_game_url="https://m.sports.naver.com/game/202612050426223/preview",
        path=path,
    )
    loaded = load_projects(path=path)
    assert loaded == (created,)
    assert loaded[0].source_folder_id == "1AbCdEfGhIjKlMnOpQ"
    assert loaded[0].naver_game_url.endswith("/game/202612050426223/preview")


def test_create_project_폴더_아이디가_이상하면_거부(tmp_path):
    with pytest.raises(RuntimeError, match="폴더 주소 또는 ID"):
        create_project("봄 리그", "soccer", source_folder_id="https://x.y/z", path=tmp_path / "p.json")


def test_create_project_네이버_링크가_이상하면_거부(tmp_path):
    with pytest.raises(RuntimeError, match="네이버 경기 주소"):
        create_project("봄 리그", "soccer", naver_game_url="https://naver.com", path=tmp_path / "p.json")


def test_옛_파일은_폴더와_네이버_링크가_빈_문자열(tmp_path):
    path = tmp_path / "projects.json"
    created = create_project("봄 리그", "soccer", path=path)
    assert created.source_folder_id == ""
    assert created.naver_game_url == ""


def test_update_source_folder_저장하고_비울_수_있다(tmp_path):
    from ui.projects import update_source_folder

    path = tmp_path / "projects.json"
    created = create_project("봄 리그", "soccer", path=path)
    changed = update_source_folder(created.project_id, "1AbCdEfGhIjKlMnOpQ", path=path)
    assert load_projects(path=path)[0].source_folder_id == "1AbCdEfGhIjKlMnOpQ"
    assert changed.created_at == created.created_at
    update_source_folder(created.project_id, "", path=path)
    assert load_projects(path=path)[0].source_folder_id == ""
    with pytest.raises(RuntimeError, match="폴더 주소 또는 ID"):
        update_source_folder(created.project_id, "??", path=path)
