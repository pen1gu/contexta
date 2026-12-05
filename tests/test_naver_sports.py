import json

import pytest

from ui.naver_sports import (
    LoadedGame,
    TeamSquad,
    game_from_payloads,
    game_id_from_url,
    load_game,
    read_json,
    roster_people,
)
from ui.projects import RosterPerson


_GAME_ID = "202612050426223"
_PAGE = f"https://m.sports.naver.com/game/{_GAME_ID}/preview"
_GAME = {
    "result": {
        "game": {
            "homeTeamFullName": "제주 SK FC",
            "awayTeamFullName": "부천FC1995",
            "homeTeamName": "제주",
            "awayTeamName": "부천",
        }
    }
}
_LINEUP = {
    "result": {
        "lineUpData": {
            "lineup": {
                "home": {
                    "formation": "4-4-2",
                    "players": [
                        [
                            {
                                "playerId": 20160156,
                                "shirtNumber": 1,
                                "name": "김동준",
                                "pos": "GK",
                            }
                        ],
                        [
                            {
                                "playerId": 20170077,
                                "shirtNumber": 7,
                                "name": "강동휘",
                                "pos": "MF",
                            }
                        ],
                    ],
                },
                "away": {
                    "formation": "3-4-3",
                    "players": [
                        [
                            {
                                "playerId": 20160010,
                                "shirtNumber": 1,
                                "name": "김형근",
                                "pos": "GK",
                            }
                        ]
                    ],
                },
            },
            "substitution": {
                "home": [
                    {
                        "playerId": 20180020,
                        "shirtNumber": 20,
                        "name": "김재민",
                        "pos": "MF",
                    }
                ],
                "away": [
                    {
                        "playerId": 20180018,
                        "shirtNumber": 18,
                        "name": "최민혁",
                        "pos": "FW",
                    }
                ],
            },
        }
    }
}
_FIRST_HALF = {
    "result": {
        "textRelayData": {
            "textRelays": [
                {
                    "no": 5,
                    "eventType": "YC",
                    "homeOrAway": "home",
                    "time": "30'",
                    "half": "1",
                    "text": "제주SK FC - 박민재 경고",
                    "playerId": 20170111,
                    "playerName": "박민재",
                },
                {
                    "no": 1,
                    "eventType": "ST",
                    "homeOrAway": "home",
                    "time": "1'",
                    "half": "1",
                    "text": "제주SK FC - 슈팅",
                    "playerId": 20170077,
                    "playerName": "강동휘",
                },
            ]
        }
    }
}
_SECOND_HALF = {
    "result": {
        "textRelayData": {
            "textRelays": [
                {
                    "no": 67,
                    "eventType": "OS",
                    "homeOrAway": "home",
                    "time": "+3",
                    "half": "2",
                    "text": "제주SK FC - 네게바 오프사이드",
                    "playerId": 20190001,
                    "playerName": "네게바",
                },
                {
                    "no": 60,
                    "eventType": "CH",
                    "homeOrAway": "home",
                    "time": "70'",
                    "half": "2",
                    "text": "제주SK FC - 김재민 in / 강동휘 out",
                    "playerId": 20180020,
                    "playerName": "김재민",
                },
                {
                    "no": 50,
                    "eventType": "GL",
                    "homeOrAway": "home",
                    "time": "64'",
                    "half": "2",
                    "text": "제주SK FC - 이건희 골",
                    "playerId": 20190064,
                    "playerName": "이건희",
                },
                {
                    "no": 40,
                    "eventType": "GL",
                    "homeOrAway": "home",
                    "time": "55'",
                    "half": "2",
                    "text": "제주SK FC - 박민재 골",
                    "playerId": 20170111,
                    "playerName": "박민재",
                },
                {
                    "no": 30,
                    "eventType": "GL",
                    "homeOrAway": "home",
                    "time": "46'",
                    "half": "2",
                    "text": "제주SK FC - 네게바 골",
                    "playerId": 20190001,
                    "playerName": "네게바",
                },
            ]
        }
    }
}


def test_game_id_from_url_경기_주소에서_번호만_꺼낸다():
    assert game_id_from_url(_PAGE) == _GAME_ID


def test_game_id_from_url_경기_번호가_없으면_오류():
    with pytest.raises(RuntimeError, match="주소를 확인하지 못했습니다"):
        game_id_from_url("https://m.sports.naver.com/preview")


def test_load_game_주소가_아니면_요청하지_않는다():
    def read_json(url):
        raise AssertionError(url)

    with pytest.raises(RuntimeError, match="주소를 확인하지 못했습니다"):
        load_game("https://m.sports.naver.com/preview", read_json=read_json)


def test_load_game_전후반_문자중계와_라인업만_요청한다():
    seen = []

    def fake(url):
        seen.append(url)
        if url.endswith("/lineup"):
            return _LINEUP
        if url.endswith("half=1"):
            return _FIRST_HALF
        if url.endswith("half=2"):
            return _SECOND_HALF
        if url.endswith(_GAME_ID):
            return _GAME
        raise AssertionError(url)

    loaded = load_game(_PAGE, read_json=fake)
    assert seen == [
        f"https://api-gw.sports.naver.com/schedule/games/{_GAME_ID}",
        f"https://api-gw.sports.naver.com/schedule/games/{_GAME_ID}/lineup",
        f"https://api-gw.sports.naver.com/schedule/games/{_GAME_ID}/relay?half=1",
        f"https://api-gw.sports.naver.com/schedule/games/{_GAME_ID}/relay?half=2",
    ]
    assert loaded.game_id == _GAME_ID


def test_load_game_가져오기가_실패하면_한국어_오류():
    def fake(url):
        raise TimeoutError("timed out")

    with pytest.raises(RuntimeError, match="가져오지 못했습니다") as caught:
        load_game(_PAGE, read_json=fake)
    assert isinstance(caught.value.__cause__, TimeoutError)


def test_game_from_payloads_전반_1번이_후반_추가시간보다_앞이다():
    loaded = game_from_payloads(_GAME, _LINEUP, _FIRST_HALF, _SECOND_HALF)
    assert [event.event_id for event in loaded.timeline] == [
        "1_1",
        "1_5",
        "2_30",
        "2_40",
        "2_50",
        "2_60",
        "2_67",
    ]
    assert loaded.timeline[0].half == "1"
    assert loaded.timeline[0].minute == "1'"
    assert loaded.timeline[-1].minute == "+3"
    assert loaded.timeline[-1].half == "2"
    assert loaded.timeline[-1].kind == "OS"


def test_game_from_payloads_골_세_건과_경고를_하이라이트로_고른다():
    loaded = game_from_payloads(_GAME, _LINEUP, _FIRST_HALF, _SECOND_HALF)
    goals = [event for event in loaded.timeline if event.kind == "GL"]
    cards = [event for event in loaded.timeline if event.kind == "YC"]
    assert [(event.minute, event.text) for event in goals] == [
        ("46'", "제주SK FC - 네게바 골"),
        ("55'", "제주SK FC - 박민재 골"),
        ("64'", "제주SK FC - 이건희 골"),
    ]
    assert len(cards) == 1
    assert "박민재" in cards[0].text
    assert loaded.highlight_ids == ("1_5", "2_30", "2_40", "2_50", "2_60")


def test_game_from_payloads_교체_문장에_들어간_선수와_나간_선수가_있다():
    loaded = game_from_payloads(_GAME, _LINEUP, _FIRST_HALF, _SECOND_HALF)
    changes = [event for event in loaded.timeline if event.kind == "CH"]
    assert len(changes) == 1
    assert changes[0].text == "제주SK FC - 김재민 in / 강동휘 out"
    assert "2_60" in loaded.highlight_ids


def test_game_from_payloads_양_팀_1번은_다른_선수다():
    loaded = game_from_payloads(_GAME, _LINEUP, _FIRST_HALF, _SECOND_HALF)
    home = [person for person in loaded.home.starters if person.number == "1"]
    away = [person for person in loaded.away.starters if person.number == "1"]
    assert home == [RosterPerson("20160156", "제주 SK FC", "1", "김동준")]
    assert away == [RosterPerson("20160010", "부천FC1995", "1", "김형근")]
    assert home[0].person_id != away[0].person_id
    assert loaded.home.formation == "4-4-2"
    assert loaded.away.formation == "3-4-3"
    assert [person.name for person in loaded.home.starters] == ["김동준", "강동휘"]
    assert [person.name for person in loaded.home.substitutes] == ["김재민"]
    assert [person.name for person in loaded.away.substitutes] == ["최민혁"]


def test_game_from_payloads_퇴장도_하이라이트로_고른다():
    first = {
        "result": {
            "textRelayData": {
                "textRelays": [
                    {
                        "no": 9,
                        "eventType": "RC",
                        "homeOrAway": "away",
                        "time": "80'",
                        "half": "2",
                        "text": "부천FC1995 - 퇴장",
                        "playerId": 20160010,
                        "playerName": "김형근",
                    }
                ]
            }
        }
    }
    second = {"result": {"textRelayData": {"textRelays": []}}}
    loaded = game_from_payloads(_GAME, _LINEUP, first, second)
    assert loaded.highlight_ids == ("2_9",)
    assert loaded.timeline[0].kind == "RC"


def test_game_from_payloads_본문이_아니면_오류():
    with pytest.raises(RuntimeError, match="형식이 올바르지 않습니다"):
        game_from_payloads({}, {}, {}, {})


def test_roster_people_같은_선수는_한_명이다():
    person = RosterPerson("20160156", "제주 SK FC", "1", "김동준")
    other = RosterPerson("20160010", "부천FC1995", "1", "김형근")
    game = LoadedGame(
        game_id=_GAME_ID,
        timeline=(),
        highlight_ids=(),
        home=TeamSquad("제주 SK FC", "4-4-2", (person,), (person,)),
        away=TeamSquad("부천FC1995", "3-4-3", (other,), ()),
    )
    assert roster_people(game) == (person, other)


def test_read_json_브라우저_식별과_제한_시간으로_읽는다():
    seen = {}

    class _Body:
        def read(self):
            return b'{"ok": true}'

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    def urlopen(request, timeout):
        headers = {name.lower(): value for name, value in request.header_items()}
        seen["timeout"] = timeout
        seen["agent"] = headers.get("user-agent", "")
        return _Body()

    loaded = read_json(
        f"https://api-gw.sports.naver.com/schedule/games/{_GAME_ID}",
        urlopen=urlopen,
    )
    assert loaded == {"ok": True}
    assert seen["timeout"] == 20
    assert seen["agent"].startswith("Mozilla/5.0")


def test_read_json_시간이_지나면_한국어_오류():
    def urlopen(request, timeout):
        raise TimeoutError("timed out")

    with pytest.raises(RuntimeError, match="가져오지 못했습니다") as caught:
        read_json(
            f"https://api-gw.sports.naver.com/schedule/games/{_GAME_ID}",
            urlopen=urlopen,
        )
    assert isinstance(caught.value.__cause__, TimeoutError)


def test_read_json_본문이_json이_아니면_한국어_오류():
    class _Body:
        def read(self):
            return b"not-json"

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    def urlopen(request, timeout):
        return _Body()

    with pytest.raises(RuntimeError, match="가져오지 못했습니다") as caught:
        read_json(
            f"https://api-gw.sports.naver.com/schedule/games/{_GAME_ID}",
            urlopen=urlopen,
        )
    assert isinstance(caught.value.__cause__, json.JSONDecodeError)
