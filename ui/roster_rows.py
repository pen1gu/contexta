"""선수 명단과 표 편집 행을 서로 바꾼다."""

from __future__ import annotations

import math
import uuid
from collections.abc import Callable, Iterable, Mapping

from ui.projects import RosterPerson


MANUAL_PREFIX = "manual:"


def roster_rows(
    roster: tuple[RosterPerson, ...], selected_people: tuple[str, ...]
) -> list[dict[str, object]]:
    chosen = set(selected_people)
    return [
        {
            "person_id": person.person_id,
            "team": person.team,
            "number": person.number,
            "name": person.name,
            "selected": person.person_id in chosen,
        }
        for person in roster
    ]


def roster_from_rows(
    rows: Iterable[Mapping[str, object]],
    *,
    new_id: Callable[[], str] = lambda: f"{MANUAL_PREFIX}{uuid.uuid4().hex}",
) -> tuple[tuple[RosterPerson, ...], tuple[str, ...]]:
    """표 행을 명단과 선택된 id로 바꾼다. 빈 줄은 건너뛰고 덜 채운 줄은 오류로 올린다."""
    people: list[RosterPerson] = []
    selected: list[str] = []
    seen: set[str] = set()
    for position, row in enumerate(rows, start=1):
        team = _text(row.get("team"))
        number = _text(row.get("number"))
        name = _text(row.get("name"))
        if not team and not number and not name:
            continue
        if not team or not number or not name:
            raise RuntimeError(f"{position}번째 줄의 팀, 등번호, 이름을 모두 입력해 주세요.")
        person_id = _text(row.get("person_id"))
        if not person_id or person_id in seen:
            person_id = new_id()
        seen.add(person_id)
        people.append(RosterPerson(person_id=person_id, team=team, number=number, name=name))
        if row.get("selected") is True:
            selected.append(person_id)
    return tuple(people), tuple(selected)


def _text(value: object) -> str:
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, bool) or value is None:
        return ""
    if isinstance(value, float):
        if math.isnan(value):
            return ""
        return str(int(value)) if value.is_integer() else str(value)
    if isinstance(value, int):
        return str(value)
    return ""
