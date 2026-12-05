"""다른 화면이 홈으로 돌아갈 페이지 객체를 보관한다."""

from __future__ import annotations


_home_page: object | None = None


def bind_home_page(page: object) -> None:
    """홈으로 돌아갈 페이지 객체를 연결한다."""
    global _home_page
    _home_page = page


def home_page() -> object | None:
    return _home_page
