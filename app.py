"""종목 선택, 사진 분류, 사진 검색 진입점."""

from __future__ import annotations

import logging

import streamlit as st

from ui.pages.classify import render as render_classify
from ui.pages.search import render as render_search
from ui.pages.sport import render as render_sport
from ui.theme import inject_theme

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")

st.set_page_config(
    page_title="Contexta",
    layout="wide",
    initial_sidebar_state="collapsed",
)
inject_theme()

navigation = st.navigation(
    [
        st.Page(render_sport, title="종목 선택", url_path="sport", default=True),
        st.Page(render_classify, title="사진 분류", url_path="classify"),
        st.Page(render_search, title="사진 검색", url_path="search"),
    ],
    position="top",
)
navigation.run()
