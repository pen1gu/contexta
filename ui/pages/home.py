"""프로젝트를 고르거나 만들고 사진 분류와 사진 검색으로 들어간다."""

from __future__ import annotations

import streamlit as st

from ui.mock_data import find_sport
from ui.sport_cards import render_sport_cards
from ui.projects import Project, create_project, delete_project, find_project, load_projects


_targets: dict[str, object] = {}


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
    st.session_state.pop("draft_name", None)
    st.session_state.pop("draft_sport_id", None)
    st.session_state.pop("creating_project", None)


def _render_create() -> None:
    st.title("새 프로젝트")
    st.text_input("이름", key="draft_name", max_chars=60, placeholder="프로젝트 이름 (최대 60자)")
    name = str(st.session_state.get("draft_name") or "").strip()
    sport_id = st.session_state.get("draft_sport_id")
    can_create = bool(name) and isinstance(sport_id, str) and bool(sport_id)
    
    if not name:
        st.caption("프로젝트 이름을 입력해 주세요.")
    elif not sport_id:
        st.caption("종목을 선택해 주세요.")
    
    make_column, cancel_column = st.columns(2)
    with make_column:
        if st.button(
            "만들기",
            key="create_project",
            type="primary",
            disabled=not can_create,
            use_container_width=True,
        ) and isinstance(sport_id, str):
            _commit_create(name, sport_id)
    with cancel_column:
        if st.button("취소", key="cancel_create", type="secondary", use_container_width=True):
            st.session_state.creating_project = False
            st.rerun()
    
    st.subheader("종목")
    render_sport_cards()


def _commit_create(name: str, sport_id: str) -> None:
    try:
        project = create_project(name, sport_id)
        st.session_state.active_project_id = project.project_id
        st.session_state.creating_project = False
        st.rerun()
    except RuntimeError as error:
        st.error(str(error))


def _render_list() -> None:
    st.title("프로젝트")
    if st.button("새 프로젝트", key="new_project", type="primary"):
        st.session_state.creating_project = True
        st.rerun()
    projects = load_projects()
    if not projects:
        st.info("프로젝트가 없습니다.")
        return
    for start in range(0, len(projects), 3):
        columns = st.columns(3, vertical_alignment="top")
        for column, project in zip(columns, projects[start : start + 3]):
            with column:
                _render_project_card(project)


def _render_project_card(project: Project) -> None:
    with st.container(border=True, key=f"card_project_{project.project_id}"):
        st.subheader(project.name)
        st.write(_sport_name(project.sport_id))
        if st.button(
            "열기",
            key=f"project_{project.project_id}",
            type="secondary",
            use_container_width=True,
        ):
            st.session_state.active_project_id = project.project_id
            st.rerun()


def _render_hub(project: Project) -> None:
    st.title(project.name)
    st.caption(_sport_name(project.sport_id))
    classify_column, search_column = st.columns(2)
    with classify_column:
        if st.button(
            "사진 분류",
            key="open_classify",
            type="primary",
            use_container_width=True,
        ):
            _open_page("classify")
    with search_column:
        if st.button(
            "사진 검색",
            key="open_search",
            type="primary",
            use_container_width=True,
        ):
            _open_page("search")
    list_column, delete_column = st.columns(2)
    with list_column:
        if st.button(
            "프로젝트 목록",
            key="project_list",
            type="secondary",
            use_container_width=True,
        ):
            st.session_state.pop("active_project_id", None)
            st.rerun()
    with delete_column:
        if st.session_state.get("confirm_delete") is True:
            st.warning(f'"{project.name}" 프로젝트를 삭제하시겠습니까?')
            confirm_column, cancel_column = st.columns(2)
            with confirm_column:
                if st.button("삭제", key="confirm_delete_yes", type="secondary", use_container_width=True):
                    delete_project(project.project_id)
                    st.session_state.pop("active_project_id", None)
                    st.session_state.pop("confirm_delete", None)
                    st.success(f'"{project.name}" 프로젝트를 삭제했습니다.')
                    st.rerun()
            with cancel_column:
                if st.button("취소", key="confirm_delete_no", type="primary", use_container_width=True):
                    st.session_state.pop("confirm_delete", None)
                    st.rerun()
        else:
            if st.button("삭제", key="delete_project", type="secondary", use_container_width=True):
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
