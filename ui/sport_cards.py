"""새 프로젝트에서 종목을 분류와 검색으로 고른다."""

from __future__ import annotations

import streamlit as st

from ui.mock_data import CATEGORIES, find_sport, search_sports
from ui.wizard import Draft

_ALL = "전체"


def render_sport_picker(draft: Draft) -> None:
    """분류 탭, 검색, 종목 칩을 그리고 고른 값은 draft.sport_id에 둔다."""
    category = st.pills(
        "분류",
        (_ALL, *CATEGORIES),
        selection_mode="single",
        default=_ALL,
        key="w_sport_category",
        label_visibility="collapsed",
    )
    query = st.text_input(
        "종목 검색",
        placeholder="종목 이름이나 영어 이름 (예: 축구, tennis, 하키)",
        key="sport_search_query",
    )
    matches = search_sports(query, None if category in (None, _ALL) else category)
    chosen = find_sport(draft.sport_id)
    if chosen is not None:
        st.markdown(f"선택한 종목: **{chosen.name}** · {chosen.category}")
    if not matches:
        st.info("검색 결과가 없습니다. 다른 분류를 고르거나 검색어를 바꿔 보세요.")
        return
    st.caption(f"{len(matches)}개 종목")
    with st.container(key="sport_grid"):
        for sport in matches:
            picked = draft.sport_id == sport.sport_id
            if st.button(
                sport.name,
                key=f"sport_{sport.sport_id}",
                type="primary" if picked else "secondary",
                use_container_width=True,
            ):
                draft.sport_id = sport.sport_id
                st.rerun()
