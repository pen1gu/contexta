import pytest

from ui.projects import create_project, delete_project, load_projects, update_selection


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
