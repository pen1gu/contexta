"""새 프로젝트에서 종목 카드를 고른다."""

from __future__ import annotations

import streamlit as st

from ui.mock_data import SPORTS


def render_sport_cards() -> None:
    """종목 카드를 그리고 고른 값은 세션 draft_sport_id에 둔다."""
    for start in range(0, len(SPORTS), 8):
        columns = st.columns(8, vertical_alignment="top")
        for column, sport in zip(columns, SPORTS[start : start + 8]):
            with column:
                with st.container(border=True, key=f"card_sport_{sport.sport_id}"):
                    st.subheader(sport.name)
                    picked = st.session_state.get("draft_sport_id") == sport.sport_id
                    if st.button(
                        "선택됨" if picked else "선택",
                        key=f"sport_{sport.sport_id}",
                        type="primary" if picked else "secondary",
                        use_container_width=True,
                    ):
                        _select_sport(sport.sport_id)
                        st.rerun()


def _select_sport(sport_id: str) -> None:
    if st.session_state.get("draft_sport_id") == sport_id:
        return
    st.session_state.draft_sport_id = sport_id
