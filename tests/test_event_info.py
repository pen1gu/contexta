from ui.naver_sports import event_info, game_from_payloads


def _game(**fields):
    return {"result": {"game": fields}}


def test_event_info_경기_제목과_날짜와_대회():
    info = event_info(
        _game(
            homeTeamFullName="제주 SK FC",
            awayTeamFullName="부천FC1995",
            gameDate="2026-12-05",
            gameDateTime="2026-12-05T14:00:00",
            categoryName="K리그1",
            matchRound="38",
            stadium="제주 월드컵",
        )
    )
    assert info.title == "제주 SK FC vs 부천FC1995"
    assert info.date == "2026-12-05"
    assert info.competition == "K리그1 38R"
    assert info.venue == "제주 월드컵"


def test_event_info_날짜는_시각에서도_꺼낸다():
    assert event_info(_game(gameDateTime="2026-12-05T14:00:00")).date == "2026-12-05"


def test_event_info_없는_값은_빈_문자열():
    info = event_info(_game(homeTeamFullName="제주 SK FC"))
    assert (info.title, info.date, info.competition, info.venue) == ("", "", "", "")
    assert event_info(None).title == ""
    assert event_info({"result": 3}).title == ""


def test_event_info_깨진_날짜는_무시():
    assert event_info(_game(gameDate="어제", gameDateTime="모름")).date == ""


def test_game_from_payloads_이벤트_정보를_담는다():
    side = {"formation": "4-4-2", "players": [[{"playerId": 1, "shirtNumber": 1, "name": "김동준"}]]}
    lineup = {"result": {"lineUpData": {"lineup": {"home": side, "away": side}, "substitution": {"home": [], "away": []}}}}
    relay = {"result": {"textRelayData": {"textRelays": []}}}
    game = _game(
        homeTeamFullName="제주 SK FC",
        awayTeamFullName="부천FC1995",
        gameDate="2026-12-05",
    )
    loaded = game_from_payloads(game, lineup, relay, relay, game_id="1")
    assert loaded.event_title == "제주 SK FC vs 부천FC1995"
    assert loaded.event_date == "2026-12-05"
