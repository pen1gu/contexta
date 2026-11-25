"""종목 선택에 쓰는 더미 데이터."""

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
)


def find_sport(sport_id: str | None) -> Sport | None:
    if not sport_id:
        return None
    return next((sport for sport in SPORTS if sport.sport_id == sport_id), None)
