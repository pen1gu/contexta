"""저장된 시각과 날짜를 화면에 보이는 한국어 문구로 바꾼다."""

from __future__ import annotations

from datetime import date, datetime

PLACEHOLDER = "—"


def parse_timestamp(value: str) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.astimezone()
    return parsed


def date_label(value: str) -> str:
    """ISO 시각이나 날짜를 2026.12.06 모양으로 돌려준다. 없거나 읽지 못하면 —."""
    if not value:
        return PLACEHOLDER
    try:
        parsed = date.fromisoformat(value[:10])
    except ValueError:
        return PLACEHOLDER
    return f"{parsed.year}.{parsed.month:02d}.{parsed.day:02d}"


def relative_label(value: str, *, now: datetime | None = None) -> str:
    """방금 전, n분 전, n시간 전, 어제, n일 전, 일주일이 지나면 날짜."""
    moment = parse_timestamp(value)
    if moment is None:
        return PLACEHOLDER
    current = now if now is not None else datetime.now().astimezone()
    seconds = int((current - moment).total_seconds())
    if seconds < 60:
        return "방금 전"
    if seconds < 3600:
        return f"{seconds // 60}분 전"
    if seconds < 86400:
        return f"{seconds // 3600}시간 전"
    days = seconds // 86400
    if days == 1:
        return "어제"
    if days < 7:
        return f"{days}일 전"
    return date_label(moment.date().isoformat())
