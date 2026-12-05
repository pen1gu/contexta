"""종목, 하이라이트, 인원 더미 데이터."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TimelineEntry:
    entry_id: str
    label: str


@dataclass(frozen=True)
class Person:
    person_id: str
    name: str


@dataclass(frozen=True)
class Sport:
    sport_id: str
    name: str
    timeline: tuple[TimelineEntry, ...]
    people: tuple[Person, ...]


_PERSON_NAMES: tuple[str, ...] = (
    "이서연",
    "박지호",
    "최하늘",
    "정우진",
    "한소율",
    "윤도현",
    "장예린",
    "오승민",
    "서지안",
    "배준호",
    "문가은",
    "신태윤",
    "권나래",
    "홍시우",
    "임하은",
    "강하준",
)


_EXTRA_SPORTS: tuple[tuple[str, str], ...] = (
    ("futsal", "풋살"),
    ("american_football", "미식축구"),
    ("rugby", "럭비"),
    ("handball", "핸드볼"),
    ("water_polo", "수구"),
    ("ice_hockey", "아이스하키"),
    ("field_hockey", "필드하키"),
    ("cricket", "크리켓"),
    ("lacrosse", "라크로스"),
    ("floorball", "플로어볼"),
    ("netball", "넷볼"),
    ("ultimate", "얼티밋"),
    ("gaelic_football", "게일릭 풋볼"),
    ("australian_football", "호주식 축구"),
    ("sepak_takraw", "세팍타크로"),
    ("kabaddi", "카바디"),
    ("polo", "폴로"),
    ("beach_volleyball", "비치발리볼"),
    ("softball", "소프트볼"),
    ("tennis", "테니스"),
    ("table_tennis", "탁구"),
    ("badminton", "배드민턴"),
    ("squash", "스쿼시"),
    ("pickleball", "피클볼"),
    ("racquetball", "라켓볼"),
    ("padel", "패들"),
    ("boxing", "복싱"),
    ("judo", "유도"),
    ("taekwondo", "태권도"),
    ("wrestling", "레슬링"),
    ("fencing", "펜싱"),
    ("kendo", "검도"),
    ("karate", "가라테"),
    ("jiu_jitsu", "주짓수"),
    ("muay_thai", "무에타이"),
    ("kickboxing", "킥복싱"),
    ("mma", "종합격투기"),
    ("wushu", "우슈"),
    ("sambo", "삼보"),
    ("ssireum", "씨름"),
    ("taekkyeon", "택견"),
    ("athletics", "육상"),
    ("marathon", "마라톤"),
    ("race_walking", "경보"),
    ("cross_country", "크로스컨트리"),
    ("triathlon", "철인3종"),
    ("modern_pentathlon", "근대5종"),
    ("cycling", "사이클"),
    ("mountain_biking", "산악자전거"),
    ("bmx", "BMX"),
    ("swimming", "수영"),
    ("diving", "다이빙"),
    ("artistic_swimming", "아티스틱스위밍"),
    ("open_water", "오픈워터"),
    ("surfing", "서핑"),
    ("sailing", "요트"),
    ("rowing", "조정"),
    ("canoeing", "카누"),
    ("kayaking", "카약"),
    ("rafting", "래프팅"),
    ("windsurfing", "윈드서핑"),
    ("water_skiing", "수상스키"),
    ("wakeboarding", "웨이크보드"),
    ("alpine_skiing", "알파인 스키"),
    ("cross_country_skiing", "크로스컨트리 스키"),
    ("ski_jumping", "스키점프"),
    ("snowboarding", "스노보드"),
    ("freestyle_skiing", "프리스타일 스키"),
    ("figure_skating", "피겨스케이팅"),
    ("speed_skating", "스피드스케이팅"),
    ("short_track", "쇼트트랙"),
    ("curling", "컬링"),
    ("biathlon", "바이애슬론"),
    ("luge", "루지"),
    ("skeleton", "스켈레톤"),
    ("bobsleigh", "봅슬레이"),
    ("artistic_gymnastics", "기계체조"),
    ("rhythmic_gymnastics", "리듬체조"),
    ("trampoline", "트램폴린"),
    ("archery", "양궁"),
    ("korean_archery", "국궁"),
    ("shooting", "사격"),
    ("clay_shooting", "클레이사격"),
    ("bowling", "볼링"),
    ("billiards", "당구"),
    ("darts", "다트"),
    ("golf", "골프"),
    ("disc_golf", "디스크골프"),
    ("weightlifting", "역도"),
    ("bodybuilding", "보디빌딩"),
    ("powerlifting", "파워리프팅"),
    ("crossfit", "크로스핏"),
    ("arm_wrestling", "암레슬링"),
    ("equestrian", "승마"),
    ("sport_climbing", "스포츠클라이밍"),
    ("bouldering", "볼더링"),
    ("parkour", "파쿠르"),
    ("orienteering", "오리엔티어링"),
    ("skateboarding", "스케이트보드"),
    ("roller_skating", "롤러스케이트"),
    ("inline_skating", "인라인스케이트"),
    ("auto_racing", "자동차경주"),
    ("motocross", "모터스크로스"),
    ("dancesport", "댄스스포츠"),
    ("cheerleading", "치어리딩"),
    ("rope_skipping", "줄넘기"),
    ("aerobics", "에어로빅"),
    ("yoga", "요가"),
    ("pilates", "필라테스"),
    ("esports", "이스포츠"),
    ("chess", "체스"),
    ("baduk", "바둑"),
    ("bridge", "브리지"),
    ("beach_soccer", "비치사커"),
    ("soft_tennis", "소프트테니스"),
    ("gateball", "게이트볼"),
)


def _build_sport(index: int, sport_id: str, name: str) -> Sport:
    name_count = len(_PERSON_NAMES)
    people = tuple(
        Person(
            f"{sport_id}_p{slot}",
            _PERSON_NAMES[(index * 4 + slot - 1) % name_count],
        )
        for slot in range(1, 5)
    )
    return Sport(
        sport_id=sport_id,
        name=name,
        timeline=(
            TimelineEntry(f"{sport_id}_start", "경기 시작"),
            TimelineEntry(f"{sport_id}_highlight", "주요 장면"),
            TimelineEntry(f"{sport_id}_turning_point", "결정적 순간"),
            TimelineEntry(f"{sport_id}_end", "경기 종료"),
        ),
        people=people,
    )


SPORTS: tuple[Sport, ...] = (
    Sport(
        sport_id="soccer",
        name="축구",
        timeline=(
            TimelineEntry("soccer_kickoff", "경기 시작"),
            TimelineEntry("soccer_first_goal", "선제골"),
            TimelineEntry("soccer_second_half", "후반 시작"),
            TimelineEntry("soccer_full_time", "경기 종료"),
        ),
        people=(
            Person("soccer_kim_minjun", "김민준"),
            Person("soccer_lee_seoyeon", "이서연"),
            Person("soccer_park_jiho", "박지호"),
            Person("soccer_choi_haneul", "최하늘"),
        ),
    ),
    Sport(
        sport_id="basketball",
        name="농구",
        timeline=(
            TimelineEntry("basketball_tipoff", "점프볼"),
            TimelineEntry("basketball_quarter_end", "1쿼터 종료"),
            TimelineEntry("basketball_comeback", "역전 득점"),
            TimelineEntry("basketball_full_time", "경기 종료"),
        ),
        people=(
            Person("basketball_jung_woojin", "정우진"),
            Person("basketball_han_soyul", "한소율"),
            Person("basketball_yoon_dohyun", "윤도현"),
            Person("basketball_jang_yerin", "장예린"),
        ),
    ),
    Sport(
        sport_id="volleyball",
        name="배구",
        timeline=(
            TimelineEntry("volleyball_serve", "서브 시작"),
            TimelineEntry("volleyball_set_end", "1세트 종료"),
            TimelineEntry("volleyball_match_point", "매치 포인트"),
            TimelineEntry("volleyball_full_time", "경기 종료"),
        ),
        people=(
            Person("volleyball_oh_seungmin", "오승민"),
            Person("volleyball_seo_jian", "서지안"),
            Person("volleyball_bae_junho", "배준호"),
            Person("volleyball_moon_gaeun", "문가은"),
        ),
    ),
    Sport(
        sport_id="baseball",
        name="야구",
        timeline=(
            TimelineEntry("baseball_first_inning", "1회초 시작"),
            TimelineEntry("baseball_first_hit", "선취 안타"),
            TimelineEntry("baseball_seventh_inning", "7회말 시작"),
            TimelineEntry("baseball_full_time", "경기 종료"),
        ),
        people=(
            Person("baseball_shin_taeyoon", "신태윤"),
            Person("baseball_kwon_narae", "권나래"),
            Person("baseball_hong_siwoo", "홍시우"),
            Person("baseball_lim_haeun", "임하은"),
        ),
    ),
    *(
        _build_sport(index, sport_id, name)
        for index, (sport_id, name) in enumerate(_EXTRA_SPORTS)
    ),
)


def find_sport(sport_id: str | None) -> Sport | None:
    if not sport_id:
        return None
    return next((sport for sport in SPORTS if sport.sport_id == sport_id), None)
