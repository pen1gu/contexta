"""프로젝트의 하이라이트와 인원을 고른다."""

from __future__ import annotations

import streamlit as st

from ui.mock_data import Sport, find_sport
from ui.projects import Project, find_project, update_selection
from ui.routing import home_page


def render() -> None:
    project = _current_project()
    if project is None:
        _go_home()
        return
    st.title("사진 분류")
    st.caption(project.name)
    sport = find_sport(project.sport_id)
    if sport is None:
        st.info("종목을 찾지 못했습니다.")
        return
    _render_sport(sport)
    _render_timeline(project, sport)
    _render_people(project, sport)


def _current_project() -> Project | None:
    project_id = st.session_state.get("active_project_id")
    if not isinstance(project_id, str):
        return None
    return find_project(project_id)


def _go_home() -> None:
    target = home_page()
    if target is None:
        st.error("이동할 화면을 찾지 못했습니다.")
        return
    st.switch_page(target)


def _render_sport(sport: Sport) -> None:
    with st.container(border=True, key="card_classify_sport"):
        st.caption("종목")
        st.subheader(sport.name)


def _render_timeline(project: Project, sport: Sport) -> None:
    chosen = set(project.highlight_ids)
    with st.container(border=True, key="card_timeline"):
        st.subheader("타임라인")
        for entry in sport.timeline:
            selected = entry.entry_id in chosen
            marker, body = st.columns([1, 16], vertical_alignment="center")
            with marker:
                if selected:
                    st.markdown(
                        "<span class=\"contexta-dot\"></span>",
                        unsafe_allow_html=True,
                    )
            with body:
                if st.button(
                    entry.label,
                    key=f"highlight_{entry.entry_id}",
                    type="primary" if selected else "secondary",
                    use_container_width=True,
                ):
                    _save_highlight(project, entry.entry_id)


def _render_people(project: Project, sport: Sport) -> None:
    chosen = set(project.selected_people)
    with st.container(border=True, key="card_people"):
        st.subheader("인원")
        for person in sport.people:
            selected = person.person_id in chosen
            if st.button(
                person.name,
                key=f"person_{person.person_id}",
                type="primary" if selected else "secondary",
                use_container_width=True,
            ):
                _save_person(project, person.person_id)


def _save_highlight(project: Project, entry_id: str) -> None:
    update_selection(
        project.project_id,
        _toggled(project.highlight_ids, entry_id),
        project.selected_people,
    )
    st.rerun()


def _save_person(project: Project, person_id: str) -> None:
    update_selection(
        project.project_id,
        project.highlight_ids,
        _toggled(project.selected_people, person_id),
    )
    st.rerun()


def _toggled(current: tuple[str, ...], item_id: str) -> tuple[str, ...]:
    if item_id in current:
        return tuple(current_id for current_id in current if current_id != item_id)
    return (*current, item_id)
