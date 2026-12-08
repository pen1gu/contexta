"""프로젝트 목록을 JSON 파일에 저장한다."""

from __future__ import annotations

import json
import re
import uuid
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import date, datetime
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROJECTS_PATH = PROJECT_ROOT / ".cache" / "projects.json"
_MANUAL_PERSON_PREFIX = "manual:"
_EVENT_TITLE_MAX = 80
_FOLDER_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{10,}$")
_NAVER_GAME_URL_PATTERN = re.compile(r"^https?://\S+/game/\d+")
_GAME_ID_PATTERN = re.compile(r"/game/(\d+)")


@dataclass(frozen=True)
class TimelineEvent:
    event_id: str
    minute: str
    half: str
    text: str
    kind: str


@dataclass(frozen=True)
class RosterPerson:
    person_id: str
    team: str
    number: str
    name: str


@dataclass(frozen=True)
class AutoPhoto:
    file_id: str
    name: str
    thumbnail_url: str
    situations: tuple[str, ...]


@dataclass(frozen=True)
class Project:
    project_id: str
    name: str
    sport_id: str
    highlight_ids: tuple[str, ...]
    selected_people: tuple[str, ...]
    timeline: tuple[TimelineEvent, ...] = ()
    roster: tuple[RosterPerson, ...] = ()
    created_at: str = ""
    updated_at: str = ""
    event_title: str = ""
    event_date: str = ""
    source_folder_id: str = ""
    naver_game_url: str = ""
    auto_photos: tuple[AutoPhoto, ...] = ()
    auto_summary: str = ""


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


def create_project(
    name: str,
    sport_id: str,
    *,
    event_title: str = "",
    event_date: str = "",
    source_folder_id: str = "",
    naver_game_url: str = "",
    path: Path = PROJECTS_PATH,
) -> Project:
    cleaned_name = name.strip()
    if not cleaned_name:
        raise RuntimeError("프로젝트 이름을 입력해 주세요.")
    if len(cleaned_name) > 60:
        raise RuntimeError("프로젝트 이름은 60자 이내로 입력해 주세요.")
    cleaned_title = _checked_title(event_title)
    cleaned_date = _checked_date(event_date)
    cleaned_folder = source_folder_id.strip()
    if cleaned_folder and not _FOLDER_ID_PATTERN.match(cleaned_folder):
        raise RuntimeError("드라이브 폴더 주소 또는 ID를 확인해 주세요.")
    cleaned_game_url = _checked_game_url(naver_game_url)
    existing = load_projects(path=path)
    if any(proj.name == cleaned_name for proj in existing):
        raise RuntimeError(f'"{cleaned_name}" 이름의 프로젝트가 이미 있습니다.')
    created = _now()
    project = Project(
        project_id=uuid.uuid4().hex,
        name=cleaned_name,
        sport_id=sport_id,
        highlight_ids=(),
        selected_people=(),
        timeline=(),
        roster=(),
        created_at=created,
        updated_at=created,
        event_title=cleaned_title,
        event_date=cleaned_date,
        source_folder_id=cleaned_folder,
        naver_game_url=cleaned_game_url,
    )
    save_projects((*existing, project), path=path)
    return project


def update_selection(
    project_id: str,
    highlight_ids: tuple[str, ...] | list[str],
    selected_people: tuple[str, ...] | list[str],
    *,
    path: Path = PROJECTS_PATH,
) -> Project:
    """하이라이트와 인원만 바꿔 저장한다. 프로젝트가 없으면 오류로 올린다."""

    def change(project: Project) -> Project:
        return replace(
            project,
            highlight_ids=tuple(highlight_ids),
            selected_people=tuple(selected_people),
        )

    return _update_project(project_id, path, change)


def save_imported_game(
    project_id: str,
    timeline: tuple[TimelineEvent, ...] | list[TimelineEvent],
    highlight_ids: tuple[str, ...] | list[str],
    roster: tuple[RosterPerson, ...] | list[RosterPerson],
    *,
    path: Path = PROJECTS_PATH,
) -> Project:
    """타임라인, 하이라이트, 명단을 한 번에 저장한다. 직접 추가한 선수는 남긴다."""

    def change(project: Project) -> Project:
        imported = _unique_roster(tuple(roster))
        manual = tuple(
            person
            for person in project.roster
            if person.person_id.startswith(_MANUAL_PERSON_PREFIX)
        )
        new_roster = _unique_roster((*imported, *manual))
        roster_ids = {person.person_id for person in new_roster}
        filtered_people = tuple(
            person_id for person_id in project.selected_people if person_id in roster_ids
        )
        return replace(
            project,
            highlight_ids=tuple(highlight_ids),
            selected_people=filtered_people,
            timeline=tuple(timeline),
            roster=new_roster,
        )

    return _update_project(project_id, path, change)


def add_roster_person(
    project_id: str,
    team: str,
    number: str,
    name: str,
    *,
    path: Path = PROJECTS_PATH,
) -> Project:
    """팀, 등번호, 이름을 명단에 한 명 붙인다."""
    cleaned_team = team.strip()
    cleaned_number = number.strip()
    cleaned_name = name.strip()
    if not cleaned_team or not cleaned_number or not cleaned_name:
        raise RuntimeError("팀, 등번호, 이름을 입력해 주세요.")
    person = RosterPerson(
        person_id=f"{_MANUAL_PERSON_PREFIX}{uuid.uuid4().hex}",
        team=cleaned_team,
        number=cleaned_number,
        name=cleaned_name,
    )

    def change(project: Project) -> Project:
        return replace(
            project,
            roster=(*project.roster, person),
        )

    return _update_project(project_id, path, change)


def update_source_folder(
    project_id: str, source_folder_id: str, *, path: Path = PROJECTS_PATH
) -> Project:
    """프로젝트의 드라이브 사진 폴더 ID를 바꾼다. 빈 값이면 지운다."""
    cleaned = source_folder_id.strip()
    if cleaned and not _FOLDER_ID_PATTERN.match(cleaned):
        raise RuntimeError("드라이브 폴더 주소 또는 ID를 확인해 주세요.")

    def change(project: Project) -> Project:
        return replace(project, source_folder_id=cleaned)

    return _update_project(project_id, path, change)


def save_roster(
    project_id: str,
    roster: tuple[RosterPerson, ...] | list[RosterPerson],
    selected_people: tuple[str, ...] | list[str],
    *,
    path: Path = PROJECTS_PATH,
) -> Project:
    """명단과 촬영 대상을 통째로 바꾼다. 명단에 없는 선택은 뺀다."""
    unique = _unique_roster(tuple(roster))
    roster_ids = {person.person_id for person in unique}

    def change(project: Project) -> Project:
        return replace(
            project,
            roster=unique,
            selected_people=tuple(item for item in selected_people if item in roster_ids),
        )

    return _update_project(project_id, path, change)


def update_event_info(
    project_id: str,
    *,
    event_title: str | None = None,
    event_date: str | None = None,
    naver_game_url: str | None = None,
    path: Path = PROJECTS_PATH,
) -> Project:
    """넘긴 값만 경기 정보에 반영한다. None은 그대로 둔다."""
    title = None if event_title is None else _checked_title(event_title)
    day = None if event_date is None else _checked_date(event_date)
    game_url = None if naver_game_url is None else _checked_game_url(naver_game_url)

    def change(project: Project) -> Project:
        return replace(
            project,
            event_title=project.event_title if title is None else title,
            event_date=project.event_date if day is None else day,
            naver_game_url=project.naver_game_url if game_url is None else game_url,
        )

    return _update_project(project_id, path, change)


def connect_naver_game(
    project_id: str,
    naver_game_url: str,
    timeline: tuple[TimelineEvent, ...] | list[TimelineEvent],
    highlight_ids: tuple[str, ...] | list[str],
    roster: tuple[RosterPerson, ...] | list[RosterPerson],
    *,
    event_title: str = "",
    event_date: str = "",
    path: Path = PROJECTS_PATH,
) -> Project:
    """만든 뒤에도 네이버 경기를 연결하거나 바꾼다. 새 프로젝트 만들기와 같은 데이터를 저장한다.

    경기 제목과 날짜는 프로젝트에 비어 있을 때만 불러온 값으로 채운다.
    다른 경기로 바꾸면 타임라인과 하이라이트도 새 경기로 바꾸고, 같은 경기면 있던 값을 남긴다.
    명단은 save_imported_game 규칙대로 불러온 선수로 바꾸고 직접 추가한 선수는 남긴다.
    """
    cleaned_url = _checked_game_url(naver_game_url)
    if not cleaned_url:
        raise RuntimeError("네이버 경기 주소를 확인하지 못했습니다.")
    project = find_project(project_id, path=path)
    if project is None:
        raise RuntimeError("프로젝트를 찾지 못했습니다.")
    other_game = bool(project.naver_game_url) and _game_id(project.naver_game_url) != _game_id(cleaned_url)
    update_event_info(
        project_id,
        event_title=None if project.event_title else (event_title or None),
        event_date=None if project.event_date else (event_date or None),
        naver_game_url=cleaned_url,
        path=path,
    )
    return save_imported_game(
        project_id,
        timeline if other_game else (project.timeline or timeline),
        highlight_ids if other_game else (project.highlight_ids or highlight_ids),
        roster,
        path=path,
    )


def disconnect_naver_game(project_id: str, *, path: Path = PROJECTS_PATH) -> Project:
    """네이버 경기 링크만 지운다. 불러온 타임라인, 명단, 경기 제목과 날짜는 남긴다."""
    return update_event_info(project_id, naver_game_url="", path=path)


def save_auto_classification(
    project_id: str,
    photos: tuple[AutoPhoto, ...] | list[AutoPhoto],
    summary: str,
    *,
    path: Path = PROJECTS_PATH,
) -> Project:
    """자동 분류 결과를 통째로 바꿔 저장한다. 다시 분류하면 이전 결과는 사라진다."""
    return _update_project(
        project_id,
        path,
        lambda project: replace(project, auto_photos=tuple(photos), auto_summary=summary),
    )


def touch_project(project_id: str, *, path: Path = PROJECTS_PATH) -> Project:
    """프로젝트를 연 시각을 마지막 작업 시각으로 남긴다."""
    return _update_project(project_id, path, lambda project: project)


def delete_project(project_id: str, *, path: Path = PROJECTS_PATH) -> None:
    """목록에서 프로젝트를 지운다. 없으면 오류로 올린다."""
    projects = load_projects(path=path)
    remaining = tuple(project for project in projects if project.project_id != project_id)
    if len(remaining) == len(projects):
        raise RuntimeError("프로젝트를 찾지 못했습니다.")
    save_projects(remaining, path=path)


def _update_project(
    project_id: str,
    path: Path,
    change: Callable[[Project], Project],
) -> Project:
    updated: Project | None = None
    replaced: list[Project] = []
    for project in load_projects(path=path):
        if project.project_id != project_id:
            replaced.append(project)
            continue
        updated = replace(change(project), updated_at=_now())
        replaced.append(updated)
    if updated is None:
        raise RuntimeError("프로젝트를 찾지 못했습니다.")
    save_projects(tuple(replaced), path=path)
    return updated


def _unique_roster(people: tuple[RosterPerson, ...]) -> tuple[RosterPerson, ...]:
    seen: set[str] = set()
    unique: list[RosterPerson] = []
    for person in people:
        if person.person_id in seen:
            continue
        seen.add(person.person_id)
        unique.append(person)
    return tuple(unique)


def _document(projects: tuple[Project, ...]) -> dict[str, list[dict[str, object]]]:
    return {
        "projects": [
            {
                "project_id": project.project_id,
                "name": project.name,
                "sport_id": project.sport_id,
                "highlight_ids": list(project.highlight_ids),
                "selected_people": list(project.selected_people),
                "timeline": [_timeline_document(event) for event in project.timeline],
                "roster": [_roster_document(person) for person in project.roster],
                "created_at": project.created_at,
                "updated_at": project.updated_at,
                "event_title": project.event_title,
                "event_date": project.event_date,
                "source_folder_id": project.source_folder_id,
                "naver_game_url": project.naver_game_url,
                "auto_photos": [
                    {
                        "file_id": photo.file_id,
                        "name": photo.name,
                        "thumbnail_url": photo.thumbnail_url,
                        "situations": list(photo.situations),
                    }
                    for photo in project.auto_photos
                ],
                "auto_summary": project.auto_summary,
            }
            for project in projects
        ]
    }


def _timeline_document(event: TimelineEvent) -> dict[str, str]:
    return {
        "event_id": event.event_id,
        "minute": event.minute,
        "half": event.half,
        "text": event.text,
        "kind": event.kind,
    }


def _roster_document(person: RosterPerson) -> dict[str, str]:
    return {
        "person_id": person.person_id,
        "team": person.team,
        "number": person.number,
        "name": person.name,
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
        timeline=_timeline(item, path),
        roster=_roster(item, path),
        created_at=_optional_text(item, "created_at", path),
        updated_at=_optional_text(item, "updated_at", path),
        event_title=_optional_text(item, "event_title", path),
        event_date=_optional_text(item, "event_date", path),
        source_folder_id=_optional_text(item, "source_folder_id", path),
        naver_game_url=_optional_text(item, "naver_game_url", path),
        auto_photos=_auto_photos(item, path),
        auto_summary=_optional_text(item, "auto_summary", path),
    )


def _auto_photos(item: dict, path: Path) -> tuple[AutoPhoto, ...]:
    value = item.get("auto_photos")
    if value is None:
        return ()
    if not isinstance(value, list):
        raise _format_error(path)
    photos: list[AutoPhoto] = []
    for entry in value:
        if not isinstance(entry, dict):
            raise _format_error(path)
        photos.append(
            AutoPhoto(
                file_id=_text(entry, "file_id", path),
                name=_text(entry, "name", path),
                thumbnail_url=_optional_text(entry, "thumbnail_url", path),
                situations=_strings(entry.get("situations"), path),
            )
        )
    return tuple(photos)


def _timeline(item: dict, path: Path) -> tuple[TimelineEvent, ...]:
    if "timeline" not in item:
        return ()
    value = item["timeline"]
    if not isinstance(value, list):
        raise _format_error(path)
    return tuple(_timeline_event(entry, path) for entry in value)


def _timeline_event(entry: object, path: Path) -> TimelineEvent:
    if not isinstance(entry, dict):
        raise _format_error(path)
    return TimelineEvent(
        event_id=_text(entry, "event_id", path),
        minute=_text(entry, "minute", path),
        half=_text(entry, "half", path),
        text=_text(entry, "text", path),
        kind=_text(entry, "kind", path),
    )


def _roster(item: dict, path: Path) -> tuple[RosterPerson, ...]:
    if "roster" not in item:
        return ()
    value = item["roster"]
    if not isinstance(value, list):
        raise _format_error(path)
    return tuple(_roster_person(entry, path) for entry in value)


def _roster_person(entry: object, path: Path) -> RosterPerson:
    if not isinstance(entry, dict):
        raise _format_error(path)
    return RosterPerson(
        person_id=_text(entry, "person_id", path),
        team=_text(entry, "team", path),
        number=_text(entry, "number", path),
        name=_text(entry, "name", path),
    )


def _text(item: dict, key: str, path: Path) -> str:
    value = item.get(key)
    if not isinstance(value, str):
        raise _format_error(path)
    return value


def _checked_title(text: str) -> str:
    cleaned = text.strip()
    if len(cleaned) > _EVENT_TITLE_MAX:
        raise RuntimeError(f"경기 제목은 {_EVENT_TITLE_MAX}자 이내로 입력해 주세요.")
    return cleaned


def _checked_date(text: str) -> str:
    cleaned = text.strip()
    if cleaned:
        try:
            date.fromisoformat(cleaned)
        except ValueError as error:
            raise RuntimeError("경기 날짜는 2026-12-06 모양으로 입력해 주세요.") from error
    return cleaned


def _game_id(url: str) -> str:
    matched = _GAME_ID_PATTERN.search(url)
    return matched.group(1) if matched else ""


def _checked_game_url(text: str) -> str:
    cleaned = text.strip()
    if cleaned and not _NAVER_GAME_URL_PATTERN.match(cleaned):
        raise RuntimeError("네이버 경기 주소를 확인하지 못했습니다.")
    return cleaned


def _optional_text(item: dict, key: str, path: Path) -> str:
    value = item.get(key)
    if value is None:
        return ""
    if not isinstance(value, str):
        raise _format_error(path)
    return value


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _strings(value: object, path: Path) -> tuple[str, ...]:
    if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
        raise _format_error(path)
    return tuple(value)


def _format_error(path: Path) -> RuntimeError:
    return RuntimeError(
        f"프로젝트 목록 형식이 올바르지 않습니다. {path} 를 삭제한 뒤 다시 시도해 주세요."
    )
