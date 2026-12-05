"""홈, 사진 분류, 사진 검색 진입점."""

from __future__ import annotations

import logging
import os
from pathlib import Path

import streamlit as st

from ui.pages.classify import render as render_classify
from ui.pages.home import bind_targets, render as render_home
from ui.pages.search import render as render_search
from ui.routing import bind_home_page
from ui.theme import inject_theme

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")

st.set_page_config(
    page_title="Contexta",
    layout="wide",
    initial_sidebar_state="collapsed",
)
inject_theme()

home_page = st.Page(render_home, title="홈", url_path="home", default=True)
bind_home_page(home_page)
pages = [home_page]
active_project_id = st.session_state.get("active_project_id")
if isinstance(active_project_id, str):
    classify_page = st.Page(render_classify, title="사진 분류", url_path="classify")
    search_page = st.Page(render_search, title="사진 검색", url_path="search")
    pages.append(classify_page)
    pages.append(search_page)
    bind_targets({"classify": classify_page, "search": search_page})
else:
    bind_targets({})

navigation = st.navigation(pages, position="top")
navigation.run()
