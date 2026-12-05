"""프로젝트 목록을 JSON 파일에 저장한다."""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROJECTS_PATH = PROJECT_ROOT / ".cache" / "projects.json"


@dataclass(frozen=True)
class Project:
    project_id: str
    name: str
    sport_id: str
    highlight_ids: tuple[str, ...]
    selected_people: tuple[str, ...]


def load_projects(*, path: Path = PROJECTS_PATH) -> tuple[Project, ...]:
    """파일이 없으면 빈 튜플을 돌려준다. 깨진 JSON은 오류로 올린다."""
    if not path.is_file():
        return ()
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise RuntimeError(
            f"프로젝트 목록을 읽지 못했습니다. {path} 를 삭제한 뒤 다시 시도해 주세요."
        ) from error
    return tuple(_project_from_item(item, path) for item in _project_items(loaded, path))


def save_projects(projects: tuple[Project, ...], *, path: Path = PROJECTS_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".json.tmp")
    temporary.write_text(
        json.dumps(_document(projects), separators=(",", ":")),
        encoding="utf-8",
    )
    temporary.replace(path)


def find_project(project_id: str | None, *, path: Path = PROJECTS_PATH) -> Project | None:
    if not project_id:
        return None
    for project in load_projects(path=path):
        if project.project_id == project_id:
            return project
    return None


def create_project(name: str, sport_id: str, *, path: Path = PROJECTS_PATH) -> Project:
    project = Project(
        project_id=uuid.uuid4().hex,
        name=name,
        sport_id=sport_id,
        highlight_ids=(),
        selected_people=(),
    )
    save_projects((*load_projects(path=path), project), path=path)
    return project


def update_selection(
    project_id: str,
    highlight_ids: tuple[str, ...] | list[str],
    selected_people: tuple[str, ...] | list[str],
    *,
    path: Path = PROJECTS_PATH,
) -> Project:
    """하이라이트와 인원만 바꿔 저장한다. 프로젝트가 없으면 오류로 올린다."""
    updated: Project | None = None
    replaced: list[Project] = []
    for project in load_projects(path=path):
        if project.project_id != project_id:
            replaced.append(project)
            continue
        updated = Project(
            project_id=project.project_id,
            name=project.name,
            sport_id=project.sport_id,
            highlight_ids=tuple(highlight_ids),
            selected_people=tuple(selected_people),
        )
        replaced.append(updated)
    if updated is None:
        raise RuntimeError("프로젝트를 찾지 못했습니다.")
    save_projects(tuple(replaced), path=path)
    return updated


def delete_project(project_id: str, *, path: Path = PROJECTS_PATH) -> None:
    """목록에서 프로젝트를 지운다. 없으면 오류로 올린다."""
    projects = load_projects(path=path)
    remaining = tuple(project for project in projects if project.project_id != project_id)
    if len(remaining) == len(projects):
        raise RuntimeError("프로젝트를 찾지 못했습니다.")
    save_projects(remaining, path=path)


def _document(projects: tuple[Project, ...]) -> dict[str, list[dict[str, object]]]:
    return {
        "projects": [
            {
                "project_id": project.project_id,
                "name": project.name,
                "sport_id": project.sport_id,
                "highlight_ids": list(project.highlight_ids),
                "selected_people": list(project.selected_people),
            }
            for project in projects
        ]
    }


def _project_items(loaded: object, path: Path) -> list[object]:
    if not isinstance(loaded, dict):
        raise _format_error(path)
    projects = loaded.get("projects")
    if not isinstance(projects, list):
        raise _format_error(path)
    return projects


def _project_from_item(item: object, path: Path) -> Project:
    if not isinstance(item, dict):
        raise _format_error(path)
    return Project(
        project_id=_text(item, "project_id", path),
        name=_text(item, "name", path),
        sport_id=_text(item, "sport_id", path),
        highlight_ids=_strings(item.get("highlight_ids"), path),
        selected_people=_strings(item.get("selected_people"), path),
    )


def _text(item: dict, key: str, path: Path) -> str:
    value = item.get(key)
    if not isinstance(value, str):
        raise _format_error(path)
    return value


def _strings(value: object, path: Path) -> tuple[str, ...]:
    if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
        raise _format_error(path)
    return tuple(value)


def _format_error(path: Path) -> RuntimeError:
    return RuntimeError(
        f"프로젝트 목록 형식이 올바르지 않습니다. {path} 를 삭제한 뒤 다시 시도해 주세요."
    )
