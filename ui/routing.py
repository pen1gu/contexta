"""다른 화면이 홈으로 돌아갈 페이지 객체를 보관한다."""

from __future__ import annotations

from html import escape

import streamlit as st


_home_page: object | None = None


def bind_home_page(page: object) -> None:
    """홈으로 돌아갈 페이지 객체를 연결한다."""
    global _home_page
    _home_page = page


def home_page() -> object | None:
    return _home_page


def render_breadcrumb(project_name: str, page_label: str) -> None:
    """분류/검색 화면 위쪽의 '프로젝트명 / 화면' 경로."""
    with st.container(horizontal=True, vertical_alignment="center", key="ctx_breadcrumb"):
        target = _home_page
        if target is None:
            st.markdown(f'<span class="ctx-crumb-current">{escape(project_name)}</span>', unsafe_allow_html=True)
        else:
            st.page_link(target, label=project_name)
        st.markdown(
            f'<span class="ctx-crumb-sep" aria-hidden="true">/</span>'
            f'<span class="ctx-crumb-current">{escape(page_label)}</span>',
            unsafe_allow_html=True,
        )
