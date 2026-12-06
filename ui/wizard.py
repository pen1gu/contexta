"""새 프로젝트 마법사의 입력 값과 단계별 검사."""

from __future__ import annotations

import re
from dataclasses import dataclass

from contexta.drive import parse_folder_id

STEP_LABELS = ("이름", "종목", "경기 정보")
NAME_MAX = 60
NAVER_URL_EXAMPLE = "https://m.sports.naver.com/game/202612050426223/preview"
FOLDER_HINT = "https://drive.google.com/drive/folders/폴더ID 모양의 주소나 폴더 ID를 넣어 주세요."
_FOLDER_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{10,}$")


@dataclass
class Draft:
    name: str = ""
    sport_id: str = ""
    event_title: str = ""
    event_date: str = ""
    naver_input: str = ""
    naver_url: str = ""
    folder_input: str = ""


def name_error(name: str, existing_names: tuple[str, ...] = ()) -> str:
    cleaned = name.strip()
    if not cleaned:
        return "프로젝트 이름을 입력해 주세요."
    if len(cleaned) > NAME_MAX:
        return f"프로젝트 이름은 {NAME_MAX}자 이내로 입력해 주세요."
    if cleaned in existing_names:
        return f'"{cleaned}" 이름의 프로젝트가 이미 있습니다.'
    return ""


def folder_id_from_input(text: str) -> str:
    """드라이브 폴더 주소나 ID에서 ID만 꺼낸다. 비어 있으면 빈 문자열, 이상하면 ValueError."""
    if not text.strip():
        return ""
    folder_id = parse_folder_id(text)
    if not _FOLDER_ID_PATTERN.match(folder_id):
        raise ValueError(FOLDER_HINT)
    return folder_id


def folder_error(text: str) -> str:
    try:
        folder_id_from_input(text)
    except ValueError as error:
        return str(error)
    return ""


def step_error(draft: Draft, step: int, existing_names: tuple[str, ...] = ()) -> str:
    """그 단계에서 다음으로 넘어가지 못하는 이유. 문제가 없으면 빈 문자열."""
    if step == 0:
        return name_error(draft.name, existing_names)
    if step == 1:
        return "" if draft.sport_id else "종목을 선택해 주세요."
    if step == 2:
        return folder_error(draft.folder_input)
    return ""
