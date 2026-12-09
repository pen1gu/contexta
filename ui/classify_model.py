"""사진 분류 화면의 상황 목록과 사진 선택 로직."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from ui.projects import Project, TimelineEvent


GOAL_ID = "goal"
CELEBRATION_ID = "celebration"
BASIC_GROUP = "기본 상황"
EVENT_PREFIX = "event:"
_HALF_LABELS = {"1": "전반", "2": "후반"}


@dataclass(frozen=True)
class Situation:
    situation_id: str
    label: str
    group: str
    count: int = 0
    highlight: bool = False


@dataclass(frozen=True)
class ClassifiedPhoto:
    file_id: str
    name: str
    thumbnail_url: str


def half_label(half: str) -> str:
    return _HALF_LABELS.get(half, half)


def event_label(event: TimelineEvent) -> str:
    return f"{half_label(event.half)} {event.minute} {event.text}".strip()


def build_situations(
    project: Project,
    counts: Mapping[str, int] | None = None,
    *,
    only_highlights: bool = False,
) -> tuple[Situation, ...]:
    """기본 상황 둘과 타임라인 경기 상황을 순서대로 돌려준다."""
    found = counts or {}
    basics = (
        Situation(GOAL_ID, "골·득점", BASIC_GROUP, found.get(GOAL_ID, 0)),
        Situation(CELEBRATION_ID, "세리머니·환호", BASIC_GROUP, found.get(CELEBRATION_ID, 0)),
    )
    chosen = set(project.highlight_ids)
    events: list[Situation] = []
    for event in project.timeline:
        highlighted = event.event_id in chosen
        if only_highlights and not highlighted:
            continue
        situation_id = f"{EVENT_PREFIX}{event.event_id}"
        events.append(
            Situation(
                situation_id,
                event_label(event),
                half_label(event.half),
                found.get(situation_id, 0),
                highlighted,
            )
        )
    return (*basics, *events)


def find_situation(situations: tuple[Situation, ...], situation_id: object) -> Situation:
    for situation in situations:
        if situation.situation_id == situation_id:
            return situation
    return situations[0]


def group_situations(
    situations: tuple[Situation, ...],
) -> tuple[tuple[str, tuple[Situation, ...]], ...]:
    """그룹 이름이 처음 나온 순서대로 묶는다."""
    groups: dict[str, list[Situation]] = {}
    for situation in situations:
        groups.setdefault(situation.group, []).append(situation)
    return tuple((name, tuple(items)) for name, items in groups.items())


def toggle_member(items: tuple[str, ...], item_id: str) -> tuple[str, ...]:
    if item_id in items:
        return tuple(current for current in items if current != item_id)
    return (*items, item_id)


def classified_counts(project: Project) -> dict[str, int]:
    """상황별 사진 수. 프로젝트에 저장된 자동 분류 결과를 센다."""
    counts: dict[str, int] = {}
    for photo in project.auto_photos:
        for situation_id in photo.situations:
            counts[situation_id] = counts.get(situation_id, 0) + 1
    return counts


def photos_for(project: Project, situation: Situation) -> tuple[ClassifiedPhoto, ...]:
    """상황에 분류된 사진. 한 장이 여러 상황에 들어갈 수 있다."""
    return tuple(
        ClassifiedPhoto(photo.file_id, photo.name, photo.thumbnail_url)
        for photo in project.auto_photos
        if situation.situation_id in photo.situations
    )
