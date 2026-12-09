"""왼쪽 사이드바: 프로젝트 목록과 새 프로젝트."""

from __future__ import annotations

import streamlit as st

from ui.pages.home import _clear_draft
from ui.projects import load_projects, touch_project


def render_sidebar(home_page: object, current: str) -> None:
    projects = load_projects()
    active_id = st.session_state.get("active_project_id")
    creating = st.session_state.get("creating_project") is True
    with st.sidebar:
        if st.button("Contexta", key="side_brand", type="tertiary"):
            _go_list(home_page)
        st.markdown('<div class="ctx-side-label">프로젝트</div>', unsafe_allow_html=True)
        for project in projects:
            is_active = project.project_id == active_id and not creating
            state = "off"
            if is_active:
                state = "on" if current == "home" else "cur"
            if st.button(
                project.name,
                key=f"side_proj_{state}_{project.project_id}",
                type="tertiary",
                width="stretch",
            ):
                _open_project(project.project_id, home_page)
        if st.button("+ 새 프로젝트", key="side_new_project", type="tertiary", width="stretch"):
            _start_create(home_page)


def _open_project(project_id: str, home_page: object) -> None:
    try:
        touch_project(project_id)
    except RuntimeError as error:
        st.error(str(error))
        return
    st.session_state.active_project_id = project_id
    st.session_state.pop("creating_project", None)
    st.session_state.pop("confirm_delete", None)
    st.switch_page(home_page)


def _start_create(home_page: object) -> None:
    _clear_draft()
    st.session_state.creating_project = True
    st.session_state.wizard_step = 0
    st.switch_page(home_page)


def _go_list(home_page: object) -> None:
    st.session_state.pop("active_project_id", None)
    st.session_state.pop("creating_project", None)
    st.session_state.pop("confirm_delete", None)
    st.switch_page(home_page)
