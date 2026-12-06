"""네이버 경기 주소에서 타임라인과 명단을 가져온다."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date

from ui.projects import RosterPerson, TimelineEvent


_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)
_TIMEOUT_SECONDS = 20
_GAME_API = "https://api-gw.sports.naver.com/schedule/games"
_GAME_ID_PATTERN = re.compile(r"/game/(\d+)")
_HIGHLIGHT_KINDS = frozenset({"GL", "YC", "RC", "CH"})
_FETCH_ERROR = "네이버 경기 데이터를 가져오지 못했습니다."
_FETCH_ERRORS = (
    urllib.error.URLError,
    TimeoutError,
    json.JSONDecodeError,
    UnicodeDecodeError,
    OSError,
)
_FORMAT_ERROR = "네이버 경기 데이터 형식이 올바르지 않습니다."
_POWERSHELL_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/148.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "ko-KR,ko;q=0.9",
    "Origin": "https://m.sports.naver.com",
    "Referer": "https://m.sports.naver.com/",
    "sec-ch-ua": '"Chromium";v="148", "Not/A)Brand";v="99"',
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": '"Windows"',
    "sec-fetch-dest": "empty",
    "sec-fetch-mode": "cors",
    "sec-fetch-site": "same-site",
}


@dataclass(frozen=True)
class TeamSquad:
    team: str
    formation: str
    starters: tuple[RosterPerson, ...]
    substitutes: tuple[RosterPerson, ...]


@dataclass(frozen=True)
class LoadedGame:
    game_id: str
    timeline: tuple[TimelineEvent, ...]
    highlight_ids: tuple[str, ...]
    home: TeamSquad
    away: TeamSquad
    event_title: str = ""
    event_date: str = ""
    competition: str = ""
    venue: str = ""


def game_id_from_url(page_url: str) -> str:
    """주소에서 /game/{숫자} 경기 번호를 꺼낸다."""
    matched = _GAME_ID_PATTERN.search(page_url.strip())
    if matched is None:
        raise RuntimeError("네이버 경기 주소를 확인하지 못했습니다.")
    return matched.group(1)


def read_json(url: str, *, urlopen: Callable[..., object] = urllib.request.urlopen) -> object:
    """브라우저 식별과 20초 제한으로 JSON을 읽는다. 실패하면 오류로 올린다."""
    if sys.platform == "win32" and urlopen is urllib.request.urlopen:
        return _read_json_with_powershell(url)
    request = urllib.request.Request(
        url,
        headers={"User-Agent": _USER_AGENT, "Accept": "application/json"},
    )
    try:
        with urlopen(request, timeout=_TIMEOUT_SECONDS) as response:
            payload = response.read()
        if isinstance(payload, bytes):
            raw = payload.decode("utf-8")
        elif isinstance(payload, str):
            raw = payload
        else:
            raise RuntimeError(_FETCH_ERROR)
        return json.loads(raw)
    except RuntimeError:
        raise
    except _FETCH_ERRORS as error:
        raise RuntimeError(_FETCH_ERROR) from error


def _read_json_with_powershell(url: str) -> object:
    script = (
        "[Console]::OutputEncoding = [System.Text.Encoding]::UTF8\n"
        "$OutputEncoding = [System.Text.Encoding]::UTF8\n"
        "$ProgressPreference = 'SilentlyContinue'\n"
        "$headers = @{}\n"
        "($env:CONTEXTA_HEADERS | ConvertFrom-Json).PSObject.Properties "
        "| ForEach-Object { $headers[$_.Name] = [string]$_.Value }\n"
        "Invoke-WebRequest -UseBasicParsing -TimeoutSec 20 -Headers $headers "
        "-Uri $env:CONTEXTA_URL | Select-Object -ExpandProperty Content"
    )
    env = os.environ.copy()
    env["CONTEXTA_URL"] = url
    env["CONTEXTA_HEADERS"] = json.dumps(_POWERSHELL_HEADERS)
    try:
        completed = subprocess.run(
            ["powershell", "-NoProfile", "-Command", script],
            capture_output=True,
            timeout=25,
            check=False,
            env=env,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise RuntimeError(_FETCH_ERROR) from error
    if completed.returncode != 0 or not completed.stdout:
        raise RuntimeError(_FETCH_ERROR)
    try:
        if completed.stdout.startswith(b"\xff\xfe"):
            raw = completed.stdout.decode("utf-16")
        else:
            raw = completed.stdout.decode("utf-8")
    except UnicodeDecodeError as error:
        raise RuntimeError(_FETCH_ERROR) from error
    if not raw.strip():
        raise RuntimeError(_FETCH_ERROR)
    try:
        return json.loads(raw)
    except json.JSONDecodeError as error:
        raise RuntimeError(_FETCH_ERROR) from error


def load_game(page_url: str, *, read_json: Callable[[str], object] = read_json) -> LoadedGame:
    """경기 주소의 문자중계와 라인업을 타임라인과 명단으로 만든다."""
    game_id = game_id_from_url(page_url)
    root = f"{_GAME_API}/{game_id}"
    return game_from_payloads(
        _fetch(read_json, root),
        _fetch(read_json, f"{root}/lineup"),
        _fetch(read_json, f"{root}/relay?half=1"),
        _fetch(read_json, f"{root}/relay?half=2"),
        game_id=game_id,
    )


def game_from_payloads(
    game: object,
    lineup: object,
    first_half: object,
    second_half: object,
    *,
    game_id: str = "",
) -> LoadedGame:
    """경기, 라인업, 전후반 문자중계 JSON을 타임라인과 명단으로 바꾼다."""
    timeline = _timeline(first_half, second_half)
    home, away = _squads(game, lineup)
    info = event_info(game)
    return LoadedGame(
        game_id=game_id,
        timeline=timeline,
        highlight_ids=_highlight_ids(timeline),
        home=home,
        away=away,
        event_title=info.title,
        event_date=info.date,
        competition=info.competition,
        venue=info.venue,
    )


@dataclass(frozen=True)
class EventInfo:
    title: str
    date: str
    competition: str
    venue: str


def event_info(game_payload: object) -> EventInfo:
    """경기 JSON에서 제목, 날짜, 대회, 경기장을 꺼낸다. 없는 값은 빈 문자열로 둔다."""
    game = _optional_dict(_optional_dict(game_payload).get("result")).get("game")
    fields = _optional_dict(game)
    home = _optional_text(fields.get("homeTeamFullName"))
    away = _optional_text(fields.get("awayTeamFullName"))
    title = f"{home} vs {away}" if home and away else ""
    round_text = _optional_text(fields.get("matchRound"))
    competition = _optional_text(fields.get("categoryName"))
    if competition and round_text.isdecimal():
        competition = f"{competition} {round_text}R"
    return EventInfo(
        title=title,
        date=_game_date(fields),
        competition=competition,
        venue=_optional_text(fields.get("stadium")),
    )


def _optional_dict(value: object) -> dict[str, object]:
    return value if isinstance(value, dict) else {}


def _optional_text(value: object) -> str:
    return value.strip() if isinstance(value, str) else ""


def _game_date(fields: dict[str, object]) -> str:
    for key in ("gameDate", "gameDateTime"):
        text = _optional_text(fields.get(key))[:10]
        try:
            return date.fromisoformat(text).isoformat()
        except ValueError:
            continue
    return ""


def roster_people(game: LoadedGame) -> tuple[RosterPerson, ...]:
    """선발과 후보를 팀 순서대로 한 명씩 돌려준다."""
    ordered = (
        *game.home.starters,
        *game.home.substitutes,
        *game.away.starters,
        *game.away.substitutes,
    )
    seen: set[str] = set()
    unique: list[RosterPerson] = []
    for person in ordered:
        if person.person_id in seen:
            continue
        seen.add(person.person_id)
        unique.append(person)
    return tuple(unique)


def _fetch(read_json: Callable[[str], object], url: str) -> object:
    try:
        return read_json(url)
    except RuntimeError:
        raise
    except _FETCH_ERRORS as error:
        raise RuntimeError(_FETCH_ERROR) from error


def _timeline(first_half: object, second_half: object) -> tuple[TimelineEvent, ...]:
    merged = [*_relay_events(first_half), *_relay_events(second_half)]
    merged.sort(key=lambda item: item[0])
    return tuple(event for _, event in merged)


def _relay_events(payload: object) -> list[tuple[int, TimelineEvent]]:
    body = _child_dict(_child_dict(payload, "result"), "textRelayData")
    relays = _child_list(body, "textRelays")
    events: list[tuple[int, TimelineEvent]] = []
    for item in relays:
        if not isinstance(item, dict):
            raise _format_error()
        number = _event_no(item.get("no"))
        half = _clock_text(item, "half")
        events.append((number, _timeline_event(item, number, half)))
    return events


def _timeline_event(item: dict[str, object], number: int, half: str) -> TimelineEvent:
    return TimelineEvent(
        event_id=f"{half}_{number}",
        minute=_clock_text(item, "time"),
        half=half,
        text=_exact_text(item, "text"),
        kind=_exact_text(item, "eventType"),
    )


def _highlight_ids(events: tuple[TimelineEvent, ...]) -> tuple[str, ...]:
    return tuple(event.event_id for event in events if event.kind in _HIGHLIGHT_KINDS)


def _squads(game_payload: object, lineup_payload: object) -> tuple[TeamSquad, TeamSquad]:
    game = _child_dict(_child_dict(game_payload, "result"), "game")
    lineup_data = _child_dict(_child_dict(lineup_payload, "result"), "lineUpData")
    lineup = _child_dict(lineup_data, "lineup")
    substitution = _child_dict(lineup_data, "substitution")
    home_name = _team_name(game, "homeTeamFullName")
    away_name = _team_name(game, "awayTeamFullName")
    home = _team_squad(
        _child_dict(lineup, "home"),
        _child_list(substitution, "home"),
        home_name,
    )
    away = _team_squad(
        _child_dict(lineup, "away"),
        _child_list(substitution, "away"),
        away_name,
    )
    return home, away


def _team_squad(side: dict[str, object], substitutes: list[object], team: str) -> TeamSquad:
    return TeamSquad(
        team=team,
        formation=_formation(side),
        starters=_starters(side.get("players"), team),
        substitutes=tuple(_person(player, team) for player in substitutes),
    )


def _starters(value: object, team: str) -> tuple[RosterPerson, ...]:
    if not isinstance(value, list):
        raise _format_error()
    people: list[RosterPerson] = []
    for row in value:
        if not isinstance(row, list):
            raise _format_error()
        for player in row:
            people.append(_person(player, team))
    return tuple(people)


def _person(value: object, team: str) -> RosterPerson:
    if not isinstance(value, dict):
        raise _format_error()
    return RosterPerson(
        person_id=_code(value.get("playerId")),
        team=team,
        number=_code(value.get("shirtNumber")),
        name=_person_name(value),
    )


def _child(parent: object, key: str) -> object:
    if not isinstance(parent, dict) or key not in parent:
        raise _format_error()
    return parent[key]


def _child_dict(parent: object, key: str) -> dict[str, object]:
    value = _child(parent, key)
    if not isinstance(value, dict):
        raise _format_error()
    return value


def _child_list(parent: object, key: str) -> list[object]:
    value = _child(parent, key)
    if not isinstance(value, list):
        raise _format_error()
    return value


def _team_name(game: dict[str, object], key: str) -> str:
    value = game.get(key)
    if not isinstance(value, str) or not value.strip():
        raise _format_error()
    return value


def _formation(side: dict[str, object]) -> str:
    value = side.get("formation")
    if not isinstance(value, str) or not value.strip():
        raise _format_error()
    return value


def _person_name(item: dict[str, object]) -> str:
    value = item.get("name")
    if not isinstance(value, str) or not value.strip():
        raise _format_error()
    return value


def _exact_text(item: dict[str, object], key: str) -> str:
    value = item.get(key)
    if not isinstance(value, str):
        raise _format_error()
    return value


def _clock_text(item: dict[str, object], key: str) -> str:
    value = item.get(key)
    if isinstance(value, str):
        return value
    if isinstance(value, int) and not isinstance(value, bool):
        return str(value)
    raise _format_error()


def _code(value: object) -> str:
    if isinstance(value, bool):
        raise _format_error()
    if isinstance(value, int):
        return str(value)
    if isinstance(value, str) and value.strip():
        return value.strip()
    raise _format_error()


def _event_no(value: object) -> int:
    if isinstance(value, bool):
        raise _format_error()
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.isdecimal():
        return int(value)
    raise _format_error()


def _format_error() -> RuntimeError:
    return RuntimeError(_FORMAT_ERROR)
