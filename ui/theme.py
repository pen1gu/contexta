"""라이트 톤 CSS를 화면에 넣는다."""

from __future__ import annotations

import streamlit as st


_THEME_STYLE = """
<style>
@import url("https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap");

.stApp {
    background-color: #F6F4FF;
    color: #0f172a;
    font-family: "Inter", sans-serif;
}

h1, h2, h3, [data-testid="stHeading"] {
    font-family: "Space Grotesk", "Inter", sans-serif;
    color: #0f172a;
}

button[kind="primary"],
button[kind="secondary"],
button[data-testid="stBaseButton-primary"],
button[data-testid="stBaseButton-secondary"],
button[data-testid="baseButton-primary"],
button[data-testid="baseButton-secondary"] {
    border-radius: 12px;
    font-family: "Inter", sans-serif;
}

[class*="st-key-card"],
.contexta-card {
    background-color: #ffffff !important;
    border: 1px solid #e2e8f0 !important;
    border-radius: 12px !important;
}

[data-testid="stHeader"],
[data-testid="stAppHeader"] {
    background-color: #ffffff;
    border-bottom: 1px solid #e2e8f0;
}

a[data-testid="stTopNavLink"] {
    font-family: "Inter", sans-serif;
}

a[data-testid="stTopNavLink"][aria-current="page"],
a[data-testid="stTopNavLink"][aria-current="page"] span {
    color: #6366f1 !important;
}

a[data-testid="stTopNavLink"][aria-current="page"] {
    box-shadow: inset 0 -2px 0 #6366f1;
}

.contexta-line {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    margin: 0.2rem 0;
    color: #0f172a;
}

.contexta-dot {
    display: inline-block;
    width: 8px;
    height: 8px;
    border-radius: 999px;
    background: #eb6834;
    flex: 0 0 auto;
}

[class*="st-key-card_sport_"] {
    box-sizing: border-box !important;
    width: 100% !important;
    height: 268px !important;
    min-height: 268px !important;
    max-height: 268px !important;
    overflow: hidden !important;
    display: flex !important;
    flex-direction: column !important;
}

[class*="st-key-card_sport_"] > [data-testid="stElementContainer"]:first-child {
    flex: 1 1 auto !important;
    min-height: 0 !important;
}

[class*="st-key-card_sport_"] [data-testid="stHeading"] h3 {
    box-sizing: border-box !important;
    height: 196px !important;
    min-height: 196px !important;
    max-height: 196px !important;
    overflow: hidden !important;
    word-break: keep-all !important;
    overflow-wrap: break-word !important;
}

[class*="st-key-card_sport_"] > [data-testid="stElementContainer"]:last-child {
    margin-top: auto !important;
    flex: 0 0 auto !important;
}

[data-testid="stTextInput"] input {
    border: 1px solid #cbd5e1 !important;
    background-color: #ffffff !important;
}

[data-testid="stTextInput"] input:focus {
    border-color: #6366f1 !important;
    box-shadow: 0 0 0 1px #6366f1 !important;
}

h1 {
    overflow: hidden !important;
    text-overflow: ellipsis !important;
    word-break: keep-all !important;
}

[data-testid="stCaptionContainer"] {
    overflow: hidden !important;
    text-overflow: ellipsis !important;
    word-break: keep-all !important;
}
</style>
"""


def inject_theme() -> None:
    st.markdown(_THEME_STYLE, unsafe_allow_html=True)
