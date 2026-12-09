"""홈, 사진 분류, 사진 검색 진입점."""

from __future__ import annotations

import logging
import os
from pathlib import Path

import streamlit as st

from ui.pages.classify import render as render_classify
from ui.pages.home import bind_targets, render as render_home
from ui.pages.search import render as render_search
from ui.drive_connection import render_drive_connection
from ui.routing import bind_home_page
from ui.sidebar import render_sidebar
from ui.theme import inject_theme

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")


def _load_dotenv(path: Path) -> None:
    if not path.is_file():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        key, separator, raw_value = line.partition("=")
        key = key.strip()
        if not separator or not key:
            continue
        value = raw_value.strip()
        quoted = len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'"
        if quoted:
            value = value[1:-1]
        if not quoted and "#" in value:
            value = value.split("#", 1)[0].strip()
        os.environ.setdefault(key, value)


_load_dotenv(Path(__file__).resolve().parent / ".env")

st.set_page_config(
    page_title="Contexta",
    layout="wide",
    initial_sidebar_state="expanded",
)
inject_theme()

home_page = st.Page(render_home, title="홈", url_path="home", default=True)
bind_home_page(home_page)
pages = [home_page]
classify_page = None
search_page = None
active_project_id = st.session_state.get("active_project_id")
if isinstance(active_project_id, str):
    classify_page = st.Page(render_classify, title="사진 분류", url_path="classify")
    search_page = st.Page(render_search, title="사진 검색", url_path="search")
    pages.append(classify_page)
    pages.append(search_page)
    bind_targets({"classify": classify_page, "search": search_page})
else:
    bind_targets({})
    if st.query_params.get("page") in ("classify", "search"):
        render_drive_connection()
        st.query_params.clear()
        st.info("먼저 프로젝트를 선택해 주세요.")
        st.switch_page(home_page)

render_drive_connection()

navigation = st.navigation(pages, position="hidden")
render_sidebar(home_page, classify_page, search_page, navigation.url_path)
navigation.run()
