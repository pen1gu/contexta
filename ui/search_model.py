"""사진 검색 화면의 선수 선택과 입력 검사."""

from __future__ import annotations

from dataclasses import dataclass

from ui.projects import RosterPerson
from ui.wizard import folder_error

MANUAL_CHOICE = "manual"


@dataclass(frozen=True)
class PlayerChoice:
    choice_id: str
    label: str


def person_label(person: RosterPerson) -> str:
    return f"{person.name} · {person.team} {person.number}번"


def player_choices(roster: tuple[RosterPerson, ...]) -> tuple[PlayerChoice, ...]:
    """명단 선수들과 목록에 없는 사람을 직접 쓰는 선택지."""
    people = tuple(PlayerChoice(person.person_id, person_label(person)) for person in roster)
    return (*people, PlayerChoice(MANUAL_CHOICE, "목록에 없는 사람 (이름 직접 입력)"))


def result_label(
    roster: tuple[RosterPerson, ...], choice_id: str, manual_name: str
) -> str:
    """결과에 붙일 이름. 명단 선수면 그 선수 이름, 아니면 직접 쓴 이름."""
    if choice_id != MANUAL_CHOICE:
        for person in roster:
            if person.person_id == choice_id:
                return person.name
    return manual_name.strip()


def search_error(label: str, has_reference: bool, folder_text: str) -> str:
    """검색을 시작하지 못하는 이유. 문제가 없으면 빈 문자열."""
    if not label.strip():
        return "찾을 선수를 고르거나 이름을 입력해 주세요."
    if not has_reference:
        return "기준 사진을 업로드해 주세요."
    if not folder_text.strip():
        return "사진 폴더 ID 또는 URL을 입력해 주세요."
    return folder_error(folder_text)
