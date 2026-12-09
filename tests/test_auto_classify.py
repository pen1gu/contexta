from datetime import datetime

from ui.auto_classify import (
    classify_files,
    event_minute,
    parse_clock_time,
    shot_to_match_minute,
    situations_for_caption,
    situations_for_minute,
    stoppage_minutes,
    summary_text,
    timed_events,
)
from ui.classify_model import (
    CELEBRATION_ID,
    GOAL_ID,
    Situation,
    classified_counts,
    photos_for,
)
from ui.projects import (
    AutoPhoto,
    RosterPerson,
    TimelineEvent,
    create_project,
    load_projects,
    save_auto_classification,
)

KICKOFF = datetime(2026, 11, 21, 14, 0, 0)
TIMELINE = (
    TimelineEvent("1_1", "10'", "1", "수원 삼성 - 김주찬 슈팅", "ST"),
    TimelineEvent("1_2", "19'", "1", "수원 삼성 - 김주찬 골", "GL"),
    TimelineEvent("1_3", "+2", "1", "경남FC - 이중민 파울", "FO"),
    TimelineEvent("2_4", "45'", "2", "수원 삼성 - 루이스 슈팅", "ST"),
    TimelineEvent("2_5", "63'", "2", "수원 삼성 - 루이스 골", "GL"),
    TimelineEvent("2_6", "70'", "2", "수원 삼성 - 루이스 골", "GL"),
    TimelineEvent("2_7", "76'", "2", "수원 삼성 - 고종현 경고", "YC"),
    TimelineEvent("2_8", "+3", "2", "경남FC - 김현오 오프사이드", "OS"),
)
ROSTER = (
    RosterPerson("1", "수원", "10", "김주찬"),
    RosterPerson("2", "수원", "9", "루이스"),
    RosterPerson("3", "수원", "4", "고종현"),
)


def _project(tmp_path):
    from dataclasses import replace

    created = create_project("테스트", "soccer", path=tmp_path / "p.json")
    return replace(created, timeline=TIMELINE, roster=ROSTER)


def test_event_minute_분_표기를_경기_분으로_바꾼다():
    assert event_minute(TIMELINE[1]) == 19.0
    assert event_minute(TIMELINE[2]) == 47.0
    assert event_minute(TIMELINE[7]) == 93.0
    assert event_minute(TimelineEvent("x", "?", "1", "t", "ST")) is None
    assert stoppage_minutes(TIMELINE, "1") == 2
    assert stoppage_minutes(TIMELINE, "2") == 3


def test_parse_clock_time_exif와_iso를_읽는다():
    assert parse_clock_time("2026:11:21 14:05:03") == datetime(2026, 11, 21, 14, 5, 3)
    assert parse_clock_time("2026-11-21T14:00:00") == KICKOFF
    assert parse_clock_time("") is None
    assert parse_clock_time("모름") is None


def test_shot_to_match_minute_전반_하프타임_후반을_나눈다():
    def at(hour, minute, second=0):
        return datetime(2026, 11, 21, hour, minute, second)

    assert shot_to_match_minute(at(14, 19), KICKOFF, TIMELINE) == (19.0, "")
    assert shot_to_match_minute(at(13, 55), KICKOFF, TIMELINE) == (None, "경기 시작 전 촬영")
    assert shot_to_match_minute(at(14, 46, 30), KICKOFF, TIMELINE)[0] == 46.5
    assert shot_to_match_minute(at(15, 0), KICKOFF, TIMELINE) == (None, "하프타임 촬영")
    # 후반 시작 = 14:00 + 45 + 2 + 15 = 15:02
    assert shot_to_match_minute(at(15, 2), KICKOFF, TIMELINE) == (45.0, "")
    assert shot_to_match_minute(at(16, 30), KICKOFF, TIMELINE) == (None, "경기 종료 후 촬영")
    assert shot_to_match_minute(at(15, 20), KICKOFF, TIMELINE) == (63.0, '')


def test_situations_for_minute_골은_골과_세리머니에도_들어간다():
    events = timed_events(TIMELINE)
    assert situations_for_minute(19.5, events) == (GOAL_ID, CELEBRATION_ID, "event:1_2")
    # 골 -1분 안: 골에는 들어가지만 아직 세리머니는 아니다
    assert situations_for_minute(18.2, events) == (GOAL_ID, "event:1_2")
    # 골 +3분: 이벤트 창(+2) 밖이라 세리머니만
    assert situations_for_minute(22.0, events) == (CELEBRATION_ID,)
    assert situations_for_minute(30.0, events) == ()
    # 10분 슈팅 창(9~12)
    assert situations_for_minute(9.0, events) == ("event:1_1",)
    assert situations_for_minute(12.1, events) == ()


def test_situations_for_caption_골_키워드와_선수_이벤트를_맞춘다(tmp_path):
    project = _project(tmp_path)
    assert situations_for_caption("[포토] 루이스, 선제골 터뜨리며", project) == (GOAL_ID, "event:2_5", "event:2_6")
    assert situations_for_caption("[포토] 김주찬 득점 후 세리머니", project) == (GOAL_ID, CELEBRATION_ID, "event:1_2")
    assert situations_for_caption("[포토] 고종현, 경고 받고 항의", project) == ("event:2_7",)
    assert situations_for_caption("[포토] 수원 홈팬들의 열정적인 응원", project) == ()
    assert situations_for_caption("[포토] 환호하는 팬들", project) == (CELEBRATION_ID,)


def test_situations_for_caption_골키퍼는_골이_아니다(tmp_path):
    project = _project(tmp_path)
    assert situations_for_caption("[포토] 골키퍼 선방, 골대 강타", project) == ()
    assert situations_for_caption("[포토] 동점골 기뻐하는 선수들", project) == (GOAL_ID, CELEBRATION_ID)


def test_classify_files_직접_촬영과_네이버를_따로_분류하고_미분류_이유를_센다(tmp_path):
    project = _project(tmp_path)
    files = [
        {"id": "own1", "name": "a.jpg", "thumbnailLink": "u/a=s220", "imageMediaMetadata": {"time": "2026:11:21 14:19:30"}},
        {"id": "own2", "name": "b.jpg", "thumbnailLink": "u/b=s220"},
        {"id": "own3", "name": "c.jpg", "thumbnailLink": "u/c=s220", "imageMediaMetadata": {"time": "2026:11:21 15:00:00"}},
        {"id": "own4", "name": "d.jpg", "thumbnailLink": "u/d=s220", "imageMediaMetadata": {"time": "2026:11:21 14:30:00"}},
        {
            "id": "nv1",
            "name": "1_x.jpg",
            "thumbnailLink": "u/n=s220",
            "description": "[포토] 루이스 골\n출처: 풋볼리스트 (네이버 스포츠)",
            "appProperties": {"naverPhotoId": "1"},
            "imageMediaMetadata": {"time": "2026:11:21 14:19:30"},
        },
        {"id": "nv2", "name": "2_y.jpg", "thumbnailLink": "u/m=s220", "description": "[포토] 감독 미소\n(네이버 스포츠)"},
    ]
    photos, summary = classify_files(files, project, KICKOFF)
    by_id = {photo.file_id: photo for photo in photos}
    assert set(by_id) == {"own1", "nv1"}
    assert by_id["own1"].situations == (GOAL_ID, CELEBRATION_ID, "event:1_2")
    # 네이버 사진은 EXIF 시각이 있어도 캡션만 쓴다
    assert by_id["nv1"].situations == (GOAL_ID, "event:2_5", "event:2_6")
    assert by_id["own1"].thumbnail_url == "u/a=s400"
    assert (summary.total, summary.classified, summary.own_photos, summary.naver_photos) == (6, 2, 4, 2)
    assert dict(summary.unclassified) == {
        "촬영 시각 없음": 1,
        "하프타임 촬영": 1,
        "가까운 경기 상황 없음": 1,
        "캡션에 상황 단서 없음": 1,
    }
    assert summary_text(summary) == "분류 2 · 미분류 4"


def test_classify_files_킥오프가_없으면_직접_촬영은_미분류(tmp_path):
    project = _project(tmp_path)
    files = [{"id": "own1", "name": "a.jpg", "thumbnailLink": "u", "imageMediaMetadata": {"time": "2026:11:21 14:19:30"}}]
    photos, summary = classify_files(files, project, None)
    assert photos == ()
    assert dict(summary.unclassified) == {"킥오프 시간 없음": 1}


def test_자동_분류_결과를_저장하면_배지_수와_사진_목록에_나오고_다시_저장하면_바뀐다(tmp_path):
    path = tmp_path / "p.json"
    created = create_project("테스트", "soccer", path=path)
    first = (
        AutoPhoto("f1", "a.jpg", "u1", (GOAL_ID, "event:1_2")),
        AutoPhoto("f2", "b.jpg", "u2", (CELEBRATION_ID, GOAL_ID)),
    )
    saved = save_auto_classification(created.project_id, first, "요약", path=path)
    assert load_projects(path=path)[0] == saved
    assert classified_counts(saved) == {GOAL_ID: 2, "event:1_2": 1, CELEBRATION_ID: 1}
    goal = photos_for(saved, Situation(GOAL_ID, "골", "기본 상황"))
    assert [photo.file_id for photo in goal] == ["f1", "f2"]
    again = save_auto_classification(created.project_id, (AutoPhoto("f3", "c.jpg", "u3", (GOAL_ID,)),), "새 요약", path=path)
    assert classified_counts(again) == {GOAL_ID: 1}
    assert again.auto_summary == "새 요약"


class _FakeBatch:
    def __init__(self, callback):
        self.callback = callback
        self.items = []

    def add(self, request, request_id):
        self.items.append((request, request_id))

    def execute(self):
        for request, request_id in self.items:
            self.callback(request_id, request, None)


class _FakeFiles:
    def get(self, fileId, fields, supportsAllDrives):
        return {"thumbnailLink": f"https://x/{fileId}=s220"} if fileId != "gone" else {}


class _FakeService:
    def files(self):
        return _FakeFiles()

    def new_batch_http_request(self, callback):
        return _FakeBatch(callback)


def test_fresh_thumbnail_urls_새_링크를_받고_크기를_바꾼다():
    from contexta.drive import fresh_thumbnail_urls

    urls = fresh_thumbnail_urls(_FakeService(), ["a", "gone", "b"])
    assert urls == {"a": "https://x/a=s400", "b": "https://x/b=s400"}