from ui.mock_data import CATEGORIES, SPORTS, find_sport, search_sports


def test_모든_종목은_분류를_가진다():
    assert len(SPORTS) == 120
    assert {sport.category for sport in SPORTS} <= set(CATEGORIES)


def test_모든_분류에_종목이_있다():
    for category in CATEGORIES:
        assert search_sports("", category), category


def test_대표_종목의_분류():
    assert find_sport("soccer").category == "구기"
    assert find_sport("tennis").category == "라켓"
    assert find_sport("judo").category == "격투"
    assert find_sport("marathon").category == "육상"
    assert find_sport("swimming").category == "수상"
    assert find_sport("curling").category == "동계"
    assert find_sport("golf").category == "정밀·표적"
    assert find_sport("esports").category == "기타"


def test_search_sports_이름_영어_관련_이름():
    assert [sport.sport_id for sport in search_sports("축구")][:1] == ["soccer"]
    assert "soccer" in [sport.sport_id for sport in search_sports("football")]
    assert "american_football" in [sport.sport_id for sport in search_sports("football")]
    assert "table_tennis" in [sport.sport_id for sport in search_sports("table tennis")]
    hockey = {sport.sport_id for sport in search_sports("하키")}
    assert {"ice_hockey", "field_hockey"} <= hockey
    assert search_sports("zzzz없는종목") == ()


def test_search_sports_분류_안에서만_찾는다():
    assert [sport.sport_id for sport in search_sports("하키", "동계")] == ["ice_hockey"]
    assert len(search_sports("", "동계")) == 14
