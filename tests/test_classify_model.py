from ui.classify_model import (
    CELEBRATION_ID,
    GOAL_ID,
    Situation,
    build_situations,
    classified_counts,
    event_label,
    find_situation,
    group_situations,
    photos_for,
    toggle_member,
)
from ui.projects import Project, TimelineEvent


def _project(**fields):
    base = dict(project_id="p1", name="봄 리그", sport_id="soccer", highlight_ids=(), selected_people=())
    base.update(fields)
    return Project(**base)


_FIRST = TimelineEvent("1_10", "12", "1", "제주 - 선제골", "GL")
_SECOND = TimelineEvent("2_30", "5", "2", "부천 - 경고", "YC")
_THIRD = TimelineEvent("2_31", "7", "2", "제주 - 슈팅", "SH")


def test_build_situations_타임라인이_없으면_기본_상황_둘():
    situations = build_situations(_project())
    assert [(item.situation_id, item.label, item.count) for item in situations] == [
        (GOAL_ID, "골·득점", 0),
        (CELEBRATION_ID, "세리머니·환호", 0),
    ]


def test_build_situations_타임라인_경기_상황을_이어_붙인다():
    situations = build_situations(
        _project(timeline=(_FIRST, _SECOND), highlight_ids=("1_10",))
    )
    assert [item.situation_id for item in situations] == [
        GOAL_ID,
        CELEBRATION_ID,
        "event:1_10",
        "event:2_30",
    ]
    assert situations[2].group == "전반"
    assert situations[2].highlight is True
    assert situations[3].group == "후반"
    assert situations[3].highlight is False
    assert situations[2].label == "전반 12 제주 - 선제골"


def test_build_situations_하이라이트만_보기():
    situations = build_situations(
        _project(timeline=(_FIRST, _SECOND, _THIRD), highlight_ids=("2_30",)),
        only_highlights=True,
    )
    assert [item.situation_id for item in situations] == [GOAL_ID, CELEBRATION_ID, "event:2_30"]


def test_build_situations_개수를_채운다():
    situations = build_situations(_project(), {GOAL_ID: 4})
    assert situations[0].count == 4
    assert situations[1].count == 0


def test_find_situation_없으면_첫_상황():
    situations = build_situations(_project())
    assert find_situation(situations, CELEBRATION_ID).label == "세리머니·환호"
    assert find_situation(situations, "event:없음").situation_id == GOAL_ID
    assert find_situation(situations, None).situation_id == GOAL_ID


def test_group_situations_처음_나온_순서():
    situations = build_situations(_project(timeline=(_FIRST, _SECOND, _THIRD)))
    groups = group_situations(situations)
    assert [name for name, _ in groups] == ["기본 상황", "전반", "후반"]
    assert [len(items) for _, items in groups] == [2, 1, 2]


def test_toggle_member_넣고_뺀다():
    assert toggle_member((), "a") == ("a",)
    assert toggle_member(("a", "b"), "a") == ("b",)


def test_event_label_알_수_없는_전후반은_그대로():
    event = TimelineEvent("x", "90", "ET", "연장 시작", "XX")
    assert event_label(event) == "ET 90 연장 시작"


def test_사진은_아직_없다():
    project = _project()
    assert classified_counts(project) == {}
    assert photos_for(project, Situation(GOAL_ID, "골·득점", "기본 상황")) == ()
