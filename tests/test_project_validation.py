"""프로젝트 이름 검증과 중복 검사 테스트."""

import pytest

from ui.projects import create_project, load_projects


def test_create_project_빈_이름은_거부(tmp_path):
    path = tmp_path / "projects.json"
    with pytest.raises(RuntimeError, match="프로젝트 이름을 입력해 주세요"):
        create_project("", "soccer", path=path)
    with pytest.raises(RuntimeError, match="프로젝트 이름을 입력해 주세요"):
        create_project("   ", "soccer", path=path)


def test_create_project_60자_초과는_거부(tmp_path):
    path = tmp_path / "projects.json"
    long_name = "a" * 61
    with pytest.raises(RuntimeError, match="60자 이내로 입력해 주세요"):
        create_project(long_name, "soccer", path=path)


def test_create_project_60자는_허용(tmp_path):
    path = tmp_path / "projects.json"
    name = "a" * 60
    project = create_project(name, "soccer", path=path)
    assert project.name == name


def test_create_project_중복된_이름은_거부(tmp_path):
    path = tmp_path / "projects.json"
    create_project("봄 리그", "soccer", path=path)
    with pytest.raises(RuntimeError, match="이미 있습니다"):
        create_project("봄 리그", "basketball", path=path)


def test_create_project_다른_이름은_허용(tmp_path):
    path = tmp_path / "projects.json"
    create_project("봄 리그", "soccer", path=path)
    create_project("가을 리그", "basketball", path=path)
    projects = load_projects(path=path)
    assert len(projects) == 2
    assert projects[0].name == "봄 리그"
    assert projects[1].name == "가을 리그"


def test_create_project_앞뒤_공백은_제거(tmp_path):
    path = tmp_path / "projects.json"
    project = create_project("  봄 리그  ", "soccer", path=path)
    assert project.name == "봄 리그"
