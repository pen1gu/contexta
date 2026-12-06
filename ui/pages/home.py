"""프로젝트를 고르거나 만들고 사진 분류와 사진 검색으로 들어간다."""

from __future__ import annotations

from html import escape

import streamlit as st

from ui.mock_data import find_sport
from ui.projects import (
    Project,
    create_project,
    delete_project,
    find_project,
    load_projects,
    touch_project,
)
from ui.sport_cards import render_sport_cards
from ui.time_labels import PLACEHOLDER, date_label, parse_timestamp, relative_label


_targets: dict[str, object] = {}
_WORDMARK = '<div class="ctx-wordmark"><span class="ctx-mark"></span>Contexta</div>'
_NO_EVENT = "경기 정보 없음"


def bind_targets(targets: dict[str, object]) -> None:
    """사진 분류와 사진 검색으로 이동할 페이지 객체를 연결한다."""
    _targets.clear()
    _targets.update(targets)


def render() -> None:
    if st.session_state.get("creating_project") is True:
        _render_create()
        return
    _clear_draft()
    project_id = st.session_state.get("active_project_id")
    project = find_project(project_id if isinstance(project_id, str) else None)
    if isinstance(project_id, str) and project is None:
        st.session_state.pop("active_project_id", None)
        st.rerun()
        return
    if project is None:
        _render_list()
        return
    _render_hub(project)


def _clear_draft() -> None:
    for key in ("draft_name", "draft_sport_id", "draft_event_title", "draft_event_date", "creating_project"):
        st.session_state.pop(key, None)


def _start_create() -> None:
    st.session_state.creating_project = True
    st.rerun()


def _render_create() -> None:
    st.title("새 프로젝트")
    st.text_input("이름", key="draft_name", max_chars=60, placeholder="프로젝트 이름 (최대 60자)")
    title_column, date_column = st.columns([2, 1])
    with title_column:
        st.text_input(
            "경기 제목 (선택)",
            key="draft_event_title",
            max_chars=80,
            placeholder="예: 제주 SK FC vs 울산 HD",
        )
    with date_column:
        st.date_input("경기 날짜 (선택)", value=None, key="draft_event_date", format="YYYY-MM-DD")
    name = str(st.session_state.get("draft_name") or "").strip()
    sport_id = st.session_state.get("draft_sport_id")
    can_create = bool(name) and isinstance(sport_id, str) and bool(sport_id)

    if not name:
        st.caption("프로젝트 이름을 입력해 주세요.")
    elif not sport_id:
        st.caption("종목을 선택해 주세요.")

    with st.container(horizontal=True):
        if st.button(
            "만들기",
            key="create_project",
            type="primary",
            disabled=not can_create,
        ) and isinstance(sport_id, str):
            _commit_create(name, sport_id)
        if st.button("취소", key="cancel_create", type="secondary"):
            st.session_state.creating_project = False
            st.rerun()

    st.subheader("종목")
    render_sport_cards()


def _commit_create(name: str, sport_id: str) -> None:
    event_date = st.session_state.get("draft_event_date")
    try:
        project = create_project(
            name,
            sport_id,
            event_title=str(st.session_state.get("draft_event_title") or ""),
            event_date=event_date.isoformat() if event_date is not None else "",
        )
        st.session_state.active_project_id = project.project_id
        st.session_state.creating_project = False
        st.rerun()
    except RuntimeError as error:
        st.error(str(error))


def _render_list() -> None:
    projects = load_projects()
    with st.container(horizontal=True, vertical_alignment="center", key="home_header"):
        st.markdown(_WORDMARK, unsafe_allow_html=True)
        if st.button("새 프로젝트", key="new_project", type="primary"):
            _start_create()
    if not projects:
        _render_empty()
        return
    st.markdown(
        f'<div class="ctx-section">프로젝트 <span>{len(projects)}</span></div>',
        unsafe_allow_html=True,
    )
    ordered = sorted(projects, key=_activity_time, reverse=True)
    with st.container(key="project_grid"):
        for project in ordered:
            _render_project_card(project)


def _activity_time(project: Project) -> float:
    moment = parse_timestamp(project.updated_at) or parse_timestamp(project.created_at)
    return moment.timestamp() if moment is not None else 0.0


def _render_empty() -> None:
    with st.container(key="empty_state"):
        st.markdown(
            '<div class="ctx-empty"><div class="ctx-empty-icon">📂</div>'
            '<div class="ctx-empty-title">아직 프로젝트가 없어요</div>'
            '<div class="ctx-empty-text">경기 하나를 프로젝트로 만들면 사진을 상황별로 나누고 '
            "선수별로 찾을 수 있어요.</div></div>",
            unsafe_allow_html=True,
        )
        if st.button("첫 프로젝트 만들기", key="new_project_empty", type="primary"):
            _start_create()


def _render_project_card(project: Project) -> None:
    with st.container(border=True, key=f"card_project_{project.project_id}"):
        st.markdown(_card_html(project), unsafe_allow_html=True)
        if st.button("열기", key=f"project_{project.project_id}", type="tertiary"):
            _open_project(project.project_id)


def _card_html(project: Project) -> str:
    event = escape(project.event_title) if project.event_title else f'<span class="ctx-muted">{_NO_EVENT}</span>'
    return (
        '<div class="ctx-card">'
        f'<span class="ctx-chip">{escape(_sport_name(project.sport_id))}</span>'
        f'<div class="ctx-card-title">{escape(project.name)}</div>'
        f'<div class="ctx-card-event">{event}</div>'
        '<div class="ctx-kvs">'
        f'{_kv("경기일", date_label(project.event_date))}'
        f'{_kv("만든 날짜", date_label(project.created_at))}'
        f'{_kv("마지막 작업", relative_label(project.updated_at or project.created_at))}'
        "</div></div>"
    )


def _kv(label: str, value: str) -> str:
    return f'<div class="ctx-kv"><span>{label}</span><b>{escape(value)}</b></div>'


def _open_project(project_id: str) -> None:
    try:
        touch_project(project_id)
    except RuntimeError as error:
        st.error(str(error))
        return
    st.session_state.active_project_id = project_id
    st.rerun()


def _render_hub(project: Project) -> None:
    if st.button("← 프로젝트 목록", key="project_list", type="tertiary"):
        st.session_state.pop("active_project_id", None)
        st.session_state.pop("confirm_delete", None)
        st.rerun()
    st.title(project.name)
    st.markdown(
        f'<div class="ctx-hub-chips"><span class="ctx-chip">{escape(_sport_name(project.sport_id))}</span>'
        f"<span>{escape(project.event_title) if project.event_title else _NO_EVENT}</span></div>",
        unsafe_allow_html=True,
    )
    with st.container(border=True, key="card_hub_info"):
        st.markdown(_info_html(project), unsafe_allow_html=True)
    st.markdown('<div class="ctx-section">작업</div>', unsafe_allow_html=True)
    with st.container(key="task_grid"):
        _render_task_card(
            "classify",
            "사진 분류",
            "경기 타임라인과 선수 명단에서 하이라이트와 인원을 골라, 사진을 나눌 기준을 만듭니다.",
            "사진 분류 열기",
        )
        _render_task_card(
            "search",
            "사진 검색",
            "기준 사진 한 장으로 드라이브 폴더에서 같은 사람이 나온 사진을 찾습니다.",
            "사진 검색 열기",
        )
    st.divider()
    _render_delete(project)


def _info_html(project: Project) -> str:
    items = (
        ("종목", _sport_name(project.sport_id)),
        ("경기", project.event_title or _NO_EVENT),
        ("경기일", date_label(project.event_date)),
        ("만든 날짜", date_label(project.created_at)),
        ("마지막 작업", relative_label(project.updated_at or project.created_at)),
    )
    cells = "".join(
        '<div class="ctx-info-item">'
        f'<span class="ctx-info-label">{label}</span>'
        f'<span class="ctx-info-value">{escape(value) if value != PLACEHOLDER else PLACEHOLDER}</span></div>'
        for label, value in items
    )
    return f'<div class="ctx-info">{cells}</div>'


def _render_task_card(page_key: str, title: str, description: str, button_label: str) -> None:
    with st.container(border=True, key=f"card_task_{page_key}"):
        st.markdown(
            f'<div class="ctx-task-title">{title}</div><div class="ctx-task-text">{description}</div>',
            unsafe_allow_html=True,
        )
        if st.button(button_label, key=f"open_{page_key}", type="tertiary"):
            _open_page(page_key)


def _render_delete(project: Project) -> None:
    if st.session_state.get("confirm_delete") is True:
        st.warning(f'"{project.name}" 프로젝트를 삭제하시겠습니까?')
        with st.container(horizontal=True):
            if st.button("삭제", key="confirm_delete_yes", type="secondary"):
                delete_project(project.project_id)
                st.session_state.pop("active_project_id", None)
                st.session_state.pop("confirm_delete", None)
                st.success(f'"{project.name}" 프로젝트를 삭제했습니다.')
                st.rerun()
            if st.button("취소", key="confirm_delete_no", type="primary"):
                st.session_state.pop("confirm_delete", None)
                st.rerun()
        return
    if st.button("프로젝트 삭제", key="delete_project", type="tertiary"):
        st.session_state.confirm_delete = True
        st.rerun()


def _open_page(page_key: str) -> None:
    target = _targets.get(page_key)
    if target is None:
        st.error("이동할 화면을 찾지 못했습니다.")
        return
    st.switch_page(target)


def _sport_name(sport_id: str) -> str:
    sport = find_sport(sport_id)
    if sport is None:
        return "종목을 찾지 못했습니다."
    return sport.name
