"""드라이브 사진을 촬영 시각과 네이버 캡션으로 경기 상황에 자동 분류한다.

촬영 시각 규칙 (직접 찍은 사진):
- 기준은 네이버 경기 정보의 gameDateTime(킥오프, 한국 시각). 사진의 imageMediaMetadata.time(EXIF 촬영 시각)과 같은 시계로 본다.
- 전반은 킥오프부터 45분 + 전반 추가시간(타임라인 전반의 '+N' 중 최댓값)까지.
- 하프타임은 15분으로 가정한다. 후반 시작 = 킥오프 + 45 + 전반 추가시간 + 15분.
- 후반 경기 분 = 45 + (촬영 시각 - 후반 시작). 하프타임, 경기 전, 경기 후 사진은 분류하지 않는다.
- 이벤트 시각: "19'" -> 19분, 전반 "+1" -> 46분, 후반 "+2" -> 92분.
- 사진이 이벤트 분 -1 ~ +2분 안에 있으면 그 이벤트 상황에 넣는다. 골 이벤트는 골·득점에도 넣고,
  골 분 ~ +4분 안의 사진은 세리머니·환호에도 넣는다.

네이버 사진은 캡션 키워드와 캡션 속 선수 이름 + 이벤트 종류로 분류한다. 업로드 시각은 쓰지 않는다.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta

from ui.classify_model import CELEBRATION_ID, EVENT_PREFIX, GOAL_ID
from ui.projects import AutoPhoto, Project, TimelineEvent


FIRST_HALF_MINUTES = 45
HALF_TIME_BREAK_MINUTES = 15
EVENT_WINDOW_BEFORE = 1.0
EVENT_WINDOW_AFTER = 2.0
CELEBRATION_WINDOW = 4.0
REASON_NO_SHOT_TIME = "촬영 시각 없음"
REASON_NO_KICKOFF = "킥오프 시간 없음"
REASON_BEFORE = "경기 시작 전 촬영"
REASON_HALF_TIME = "하프타임 촬영"
REASON_AFTER = "경기 종료 후 촬영"
REASON_NO_EVENT = "가까운 경기 상황 없음"
REASON_NO_CAPTION_CLUE = "캡션에 상황 단서 없음"
_STOPPAGE_BASE = {"1": 45, "2": 90, "3": 105, "4": 120}
_THUMB_SIZE = re.compile(r"=s\d+$")
_NAVER_MARK = "(네이버 스포츠)"
_GOAL_WORDS = re.compile(
    r"(?:선제|동점|역전|결승|추가|쐐기|만회|멀티)?골(?!키퍼|대|문|라인|든|절|프)|득점|해트트릭"
)
_CELEBRATION_WORDS = re.compile("세리머니|환호|기뻐|기쁨|포효|자축|얼싸안|환희")
_KIND_WORDS = (
    ("GL", _GOAL_WORDS),
    ("YC", re.compile("경고|옐로")),
    ("RC", re.compile("퇴장|레드카드")),
    ("CH", re.compile("교체|투입")),
    ("CK", re.compile("코너킥")),
    ("ST", re.compile("슈팅|슛")),
    ("FO", re.compile("파울|반칙")),
    ("PK", re.compile("페널티킥")),
)


@dataclass(frozen=True)
class AutoSummary:
    total: int
    classified: int
    own_photos: int
    naver_photos: int
    unclassified: tuple[tuple[str, int], ...]
    per_situation: tuple[tuple[str, int], ...]


def parse_clock_time(text: str) -> datetime | None:
    """'2026:11:21 14:05:03', '2026-11-21T14:00:00' 같은 시각을 읽는다. 시간대는 붙이지 않는다."""
    cleaned = str(text or "").strip()[:19]
    for pattern in ("%Y:%m:%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(cleaned, pattern)
        except ValueError:
            continue
    return None


def event_minute(event: TimelineEvent) -> float | None:
    """타임라인 분 표기를 경기 분으로 바꾼다. 읽을 수 없으면 None."""
    text = event.minute.strip()
    stoppage = re.fullmatch(r"\+(\d+)", text)
    if stoppage:
        base = _STOPPAGE_BASE.get(event.half)
        return None if base is None else float(base + int(stoppage.group(1)))
    regular = re.fullmatch(r"(\d+)'?", text)
    return float(regular.group(1)) if regular else None


def timed_events(timeline: tuple[TimelineEvent, ...]) -> tuple[tuple[TimelineEvent, float], ...]:
    pairs = ((event, event_minute(event)) for event in timeline)
    return tuple((event, minute) for event, minute in pairs if minute is not None)


def stoppage_minutes(timeline: tuple[TimelineEvent, ...], half: str) -> int:
    found = [
        int(match.group(1))
        for event in timeline
        if event.half == half
        for match in [re.fullmatch(r"\+(\d+)", event.minute.strip())]
        if match
    ]
    return max(found, default=0)


def shot_to_match_minute(
    shot: datetime, kickoff: datetime, timeline: tuple[TimelineEvent, ...]
) -> tuple[float | None, str]:
    """촬영 시각을 경기 분으로 바꾼다. 못 바꾸면 (None, 이유)."""
    elapsed = (shot - kickoff) / timedelta(minutes=1)
    if elapsed < 0:
        return None, REASON_BEFORE
    first_end = FIRST_HALF_MINUTES + stoppage_minutes(timeline, "1")
    if elapsed < first_end:
        return elapsed, ""
    second_start = first_end + HALF_TIME_BREAK_MINUTES
    if elapsed < second_start:
        return None, REASON_HALF_TIME
    minute = FIRST_HALF_MINUTES + (elapsed - second_start)
    if minute > 90 + stoppage_minutes(timeline, "2") + 3:
        return None, REASON_AFTER
    return minute, ""


def situations_for_minute(minute: float, events: tuple[tuple[TimelineEvent, float], ...]) -> tuple[str, ...]:
    goal = False
    celebration = False
    found: list[str] = []
    for event, at in events:
        if at - EVENT_WINDOW_BEFORE <= minute <= at + EVENT_WINDOW_AFTER:
            found.append(f"{EVENT_PREFIX}{event.event_id}")
            goal = goal or event.kind == "GL"
        if event.kind == "GL" and at <= minute <= at + CELEBRATION_WINDOW:
            celebration = True
    basics = [GOAL_ID] if goal else []
    if celebration:
        basics.append(CELEBRATION_ID)
    return (*basics, *found)


def situations_for_caption(caption: str, project: Project) -> tuple[str, ...]:
    """캡션 키워드와 선수 이름 + 이벤트 종류로 상황을 고른다."""
    kinds = {kind for kind, words in _KIND_WORDS if words.search(caption)}
    goal = "GL" in kinds
    celebration = bool(_CELEBRATION_WORDS.search(caption))
    if celebration:
        kinds.add("GL")
    names = [person.name for person in project.roster if person.name and person.name in caption]
    found: list[str] = []
    if names:
        for event in project.timeline:
            if event.kind in kinds and any(name in event.text for name in names):
                found.append(f"{EVENT_PREFIX}{event.event_id}")
    basics = [GOAL_ID] if goal else []
    if celebration:
        basics.append(CELEBRATION_ID)
    return (*basics, *found)


def classify_files(
    files: list[dict],
    project: Project,
    kickoff: datetime | None,
    *,
    progress: Callable[[int, int], None] | None = None,
) -> tuple[tuple[AutoPhoto, ...], AutoSummary]:
    events = timed_events(project.timeline)
    photos: list[AutoPhoto] = []
    reasons: Counter[str] = Counter()
    per_situation: Counter[str] = Counter()
    own = 0
    naver = 0
    for done, item in enumerate(files, start=1):
        if _is_naver_photo(item):
            naver += 1
            situations = situations_for_caption(_caption(item), project)
            reason = "" if situations else REASON_NO_CAPTION_CLUE
        else:
            own += 1
            situations, reason = _classify_own(item, events, project, kickoff)
        if situations:
            photos.append(
                AutoPhoto(
                    file_id=str(item.get("id") or ""),
                    name=str(item.get("name") or ""),
                    thumbnail_url=_THUMB_SIZE.sub("=s400", str(item.get("thumbnailLink") or "")),
                    situations=situations,
                )
            )
            per_situation.update(situations)
        else:
            reasons[reason] += 1
        if progress is not None:
            progress(done, len(files))
    summary = AutoSummary(
        total=len(files),
        classified=len(photos),
        own_photos=own,
        naver_photos=naver,
        unclassified=tuple(reasons.most_common()),
        per_situation=tuple(per_situation.items()),
    )
    return tuple(photos), summary


def summary_text(summary: AutoSummary) -> str:
    text = (
        f"자동 분류: 전체 {summary.total}장 중 {summary.classified}장 분류, "
        f"{summary.total - summary.classified}장 미분류 (직접 촬영 {summary.own_photos}장 · 네이버 {summary.naver_photos}장)."
    )
    if summary.unclassified:
        text += " 미분류 이유: " + ", ".join(f"{reason} {count}장" for reason, count in summary.unclassified) + "."
    return text


def auto_classify_project(
    service,
    project: Project,
    kickoff: datetime | None,
    *,
    list_files: Callable[..., list[dict]] | None = None,
    progress: Callable[[int, int], None] | None = None,
) -> tuple[tuple[AutoPhoto, ...], AutoSummary]:
    """프로젝트 사진 폴더(하위 폴더 포함)를 읽기만 하고 분류한다."""
    if list_files is None:
        from contexta.drive import list_image_files_in_tree as list_files
    files = list_files(service, project.source_folder_id)
    return classify_files(files, project, kickoff, progress=progress)


def _classify_own(
    item: dict, events: tuple[tuple[TimelineEvent, float], ...], project: Project, kickoff: datetime | None
) -> tuple[tuple[str, ...], str]:
    shot = parse_clock_time((item.get("imageMediaMetadata") or {}).get("time", ""))
    if shot is None:
        return (), REASON_NO_SHOT_TIME
    if kickoff is None:
        return (), REASON_NO_KICKOFF
    minute, reason = shot_to_match_minute(shot, kickoff, project.timeline)
    if minute is None:
        return (), reason
    situations = situations_for_minute(minute, events)
    return situations, "" if situations else REASON_NO_EVENT


def _is_naver_photo(item: dict) -> bool:
    if (item.get("appProperties") or {}).get("naverPhotoId"):
        return True
    return _NAVER_MARK in str(item.get("description") or "")


def _caption(item: dict) -> str:
    description = str(item.get("description") or "").strip()
    if description:
        return description.splitlines()[0]
    return re.sub(r"^\d+_", "", str(item.get("name") or ""))