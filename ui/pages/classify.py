"""고른 종목의 하이라이트와 인원을 카드로 모은다."""

from __future__ import annotations

import streamlit as st

from ui.mock_data import Sport, find_sport


def render() -> None:
    st.title("사진 분류")
    sport_id = st.session_state.get("selected_sport_id")
    sport = find_sport(sport_id if isinstance(sport_id, str) else None)
    if sport is None:
        st.info("종목 선택에서 하이라이트와 인원을 고르면 여기에 모입니다.")
        return
    _render_sport(sport)
    _render_highlights(sport)
    _render_people(sport)


def _id_list(key: str) -> list[str]:
    value = st.session_state.get(key) or []
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, str)]


def _render_sport(sport: Sport) -> None:
    with st.container(border=True, key="card_classify_sport"):
        st.caption("종목")
        st.subheader(sport.name)


def _render_highlights(sport: Sport) -> None:
    chosen = set(_id_list("highlight_ids"))
    labels = [entry.label for entry in sport.timeline if entry.entry_id in chosen]
    with st.container(border=True, key="card_classify_highlights"):
        st.subheader("하이라이트")
        if not labels:
            st.info("선택한 하이라이트가 없습니다.")
            return
        for label in labels:
            st.markdown(
                f"<p class=\"contexta-line\"><span class=\"contexta-dot\"></span>{label}</p>",
                unsafe_allow_html=True,
            )


def _render_people(sport: Sport) -> None:
    chosen = set(_id_list("selected_people"))
    names = [person.name for person in sport.people if person.person_id in chosen]
    with st.container(border=True, key="card_classify_people"):
        st.subheader("인원")
        if not names:
            st.info("선택한 인원이 없습니다.")
            return
        for name in names:
            st.write(name)
