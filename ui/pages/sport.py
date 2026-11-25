"""종목 카드에서 하이라이트와 인원을 고른다."""

from __future__ import annotations

import streamlit as st

from ui.mock_data import SPORTS, Sport, find_sport


def render() -> None:
    _ensure_session()
    st.title("종목 선택")
    st.caption("선택한 종목, 하이라이트, 인원은 이 세션에만 남고 새로고침하면 사라집니다.")
    _render_sport_cards()
    sport = find_sport(st.session_state.selected_sport_id)
    if sport is None:
        st.info("종목 카드를 누르면 타임라인과 인원이 열립니다.")
        return
    _render_timeline(sport)
    _render_people(sport)


def _ensure_session() -> None:
    if "selected_sport_id" not in st.session_state:
        st.session_state.selected_sport_id = None
    if "highlight_ids" not in st.session_state:
        st.session_state.highlight_ids = []
    if "selected_people" not in st.session_state:
        st.session_state.selected_people = []


def _select_sport(sport_id: str) -> None:
    if st.session_state.selected_sport_id == sport_id:
        return
    st.session_state.selected_sport_id = sport_id
    st.session_state.highlight_ids = []
    st.session_state.selected_people = []


def _toggle(state_key: str, item_id: str) -> None:
    current_ids = list(st.session_state[state_key])
    if item_id in current_ids:
        current_ids = [current_id for current_id in current_ids if current_id != item_id]
    else:
        current_ids.append(item_id)
    st.session_state[state_key] = current_ids


def _render_sport_cards() -> None:
    columns = st.columns(4, vertical_alignment="top")
    for column, sport in zip(columns, SPORTS, strict=True):
        with column:
            with st.container(border=True, key=f"card_sport_{sport.sport_id}"):
                st.subheader(sport.name)
                picked = st.session_state.selected_sport_id == sport.sport_id
                if st.button(
                    "선택됨" if picked else "선택",
                    key=f"sport_{sport.sport_id}",
                    type="primary" if picked else "secondary",
                    use_container_width=True,
                ):
                    _select_sport(sport.sport_id)
                    st.rerun()


def _render_timeline(sport: Sport) -> None:
    chosen = set(st.session_state.highlight_ids)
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
                    _toggle("highlight_ids", entry.entry_id)
                    st.rerun()


def _render_people(sport: Sport) -> None:
    chosen = set(st.session_state.selected_people)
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
                _toggle("selected_people", person.person_id)
                st.rerun()
