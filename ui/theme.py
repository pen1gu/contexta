"""라이트 톤 CSS를 화면에 넣는다."""

from __future__ import annotations

import streamlit as st


_THEME_STYLE = """
<style>
@import url("https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css");

:root {
    --ctx-bg: #ffffff;
    --ctx-bg-soft: #f7f7f5;
    --ctx-border: #e7e7e4;
    --ctx-border-strong: #d3d3cf;
    --ctx-text: #37352f;
    --ctx-muted: #66655f;
    --ctx-accent: #2383e2;
    --ctx-accent-hover: #1a6fc4;
    --ctx-accent-soft: #e8f1fb;
    --ctx-radius: 8px;
    --ctx-font: "Inter", "Pretendard", "Apple SD Gothic Neo", "Malgun Gothic", "Noto Sans KR", sans-serif;
}

.stApp {
    background-color: var(--ctx-bg);
    color: var(--ctx-text);
    font-family: var(--ctx-font);
}

.stApp button,
.stApp input,
.stApp textarea,
.stApp [data-baseweb] {
    font-family: var(--ctx-font);
}

[data-testid="stMainBlockContainer"],
.stMainBlockContainer {
    max-width: 1120px !important;
    margin-left: auto !important;
    margin-right: auto !important;
    padding: 4.5rem 1.5rem 4rem !important;
}

@media (max-width: 640px) {
    [data-testid="stMainBlockContainer"],
    .stMainBlockContainer {
        padding: 4rem 1rem 3rem !important;
    }
}

h1, h2, h3, [data-testid="stHeading"] {
    font-family: var(--ctx-font);
    color: var(--ctx-text);
    letter-spacing: -0.01em;
}

h1 {
    font-size: 1.75rem !important;
    font-weight: 700 !important;
    line-height: 1.3 !important;
    word-break: keep-all !important;
    overflow-wrap: anywhere !important;
}

h2 { font-size: 1.25rem !important; font-weight: 600 !important; }
h3 { font-size: 1.05rem !important; font-weight: 600 !important; word-break: keep-all; }

[data-testid="stCaptionContainer"] {
    color: var(--ctx-muted);
    word-break: keep-all !important;
}

[data-testid="stHeader"],
[data-testid="stAppHeader"] {
    background-color: var(--ctx-bg);
    border-bottom: 1px solid var(--ctx-border);
}

a[data-testid="stTopNavLink"] {
    font-family: var(--ctx-font);
    color: var(--ctx-muted);
}

a[data-testid="stTopNavLink"][aria-current="page"],
a[data-testid="stTopNavLink"][aria-current="page"] span {
    color: var(--ctx-text) !important;
    font-weight: 600;
}

a[data-testid="stTopNavLink"][aria-current="page"] {
    box-shadow: inset 0 -2px 0 var(--ctx-accent);
}

/* 버튼 */
button[data-testid="stBaseButton-primary"],
button[data-testid="stBaseButton-secondary"],
button[data-testid="stBaseButton-tertiary"],
button[kind="primary"],
button[kind="secondary"],
button[kind="tertiary"] {
    border-radius: 6px;
    font-weight: 500;
    box-shadow: none;
    transition: background-color 0.12s ease, border-color 0.12s ease;
}

button[data-testid="stBaseButton-primary"],
button[kind="primary"] {
    background-color: var(--ctx-accent);
    border: 1px solid var(--ctx-accent);
    color: #ffffff;
}

button[data-testid="stBaseButton-primary"] p,
button[kind="primary"] p {
    color: #ffffff;
}

button[data-testid="stBaseButton-primary"]:hover:not(:disabled),
button[kind="primary"]:hover:not(:disabled) {
    background-color: var(--ctx-accent-hover);
    border-color: var(--ctx-accent-hover);
}

button[data-testid="stBaseButton-primary"]:disabled,
button[kind="primary"]:disabled {
    background-color: #b9d6f3;
    border-color: #b9d6f3;
    color: #ffffff;
    opacity: 1;
}

button[data-testid="stBaseButton-secondary"]:disabled,
button[kind="secondary"]:disabled {
    opacity: 0.5;
}
button[data-testid="stBaseButton-secondary"],
button[kind="secondary"] {
    background-color: var(--ctx-bg);
    border: 1px solid var(--ctx-border-strong);
    color: var(--ctx-text);
}

button[data-testid="stBaseButton-secondary"]:hover:not(:disabled),
button[kind="secondary"]:hover:not(:disabled) {
    background-color: var(--ctx-bg-soft);
    border-color: var(--ctx-border-strong);
    color: var(--ctx-text);
}

button[data-testid="stBaseButton-tertiary"],
button[kind="tertiary"] {
    background: transparent;
    border: none;
    color: var(--ctx-muted);
    padding-left: 0;
    padding-right: 0;
}

button[data-testid="stBaseButton-tertiary"]:hover:not(:disabled),
button[kind="tertiary"]:hover:not(:disabled) {
    background: transparent;
    color: var(--ctx-accent);
}

/* 입력 */
[data-baseweb="input"],
[data-baseweb="base-input"],
[data-baseweb="select"] > div,
[data-testid="stDateInput"] [data-baseweb="input"] {
    border-radius: 6px !important;
    border-color: var(--ctx-border-strong) !important;
    background-color: var(--ctx-bg) !important;
}

[data-baseweb="input"]:focus-within,
[data-baseweb="base-input"]:focus-within {
    border-color: var(--ctx-accent) !important;
    box-shadow: 0 0 0 1px var(--ctx-accent) !important;
}

/* 카드 */
[class*="st-key-card_"] {
    background-color: var(--ctx-bg) !important;
    border: 1px solid var(--ctx-border) !important;
    border-radius: 10px !important;
    box-shadow: 0 1px 2px rgba(15, 15, 15, 0.04);
}

.contexta-line {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    margin: 0.2rem 0;
    color: var(--ctx-text);
}

.contexta-dot {
    display: inline-block;
    width: 8px;
    height: 8px;
    border-radius: 999px;
    background: #eb6834;
    flex: 0 0 auto;
}

/* 오른쪽 위 구글 드라이브 연결 */
.st-key-drive_connection {
    position: fixed !important;
    top: 0.55rem;
    right: 6.5rem;
    z-index: 1000000;
    width: auto !important;
}

.st-key-drive_connection [data-testid="stPopover"] button,
.st-key-drive_connection button[data-testid="stPopoverButton"] {
    background: var(--ctx-bg);
    border: 1px solid var(--ctx-border-strong);
    color: var(--ctx-text);
    border-radius: 999px;
    padding: 0.2rem 0.8rem;
    min-height: 2rem;
    font-size: 0.85rem;
    white-space: nowrap;
}

@media (max-width: 640px) {
    .st-key-drive_connection {
        right: 3.25rem;
    }
}

/* 홈 헤더 */
.st-key-home_header {
    align-items: center !important;
    justify-content: space-between !important;
    flex-wrap: nowrap !important;
    padding-bottom: 0.75rem;
    margin-bottom: 1.25rem;
    border-bottom: 1px solid var(--ctx-border);
}

.st-key-home_header [data-testid="stMarkdownContainer"] p {
    margin: 0;
}

.ctx-wordmark {
    display: inline-flex;
    align-items: center;
    gap: 0.5rem;
    font-size: 1.125rem;
    font-weight: 700;
    letter-spacing: -0.02em;
    color: var(--ctx-text);
}

.ctx-mark {
    display: inline-block;
    width: 22px;
    height: 22px;
    border-radius: 6px;
    background: radial-gradient(circle at 50% 50%, #ffffff 0 22%, var(--ctx-accent) 25%);
}

.st-key-new_project button {
    min-height: 2rem;
    padding: 0 0.85rem;
    font-size: 0.875rem;
}

.ctx-section {
    display: flex;
    align-items: baseline;
    gap: 0.5rem;
    margin: 0 0 0.75rem;
    font-size: 0.9rem;
    font-weight: 600;
    color: var(--ctx-muted);
}

.ctx-section span {
    font-weight: 500;
    color: var(--ctx-muted);
}

/* 프로젝트 카드 그리드 */
.st-key-project_grid,
.st-key-task_grid {
    display: grid !important;
    grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
    gap: 1rem !important;
    align-items: stretch;
}

.st-key-task_grid {
    grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
}

[class*="st-key-card_project_"],
[class*="st-key-card_task_"] {
    position: relative;
    transition: border-color 0.12s ease, background-color 0.12s ease;
}

[class*="st-key-card_project_"]:hover,
[class*="st-key-card_task_"]:hover {
    border-color: var(--ctx-border-strong) !important;
    background-color: #fbfbfa !important;
}

[class*="st-key-card_project_"] [data-testid="stElementContainer"],
[class*="st-key-card_project_"] [data-testid="stButton"],
[class*="st-key-card_task_"] [data-testid="stElementContainer"],
[class*="st-key-card_task_"] [data-testid="stButton"] {
    position: static !important;
}

[class*="st-key-card_project_"] button,
[class*="st-key-card_task_"] button {
    position: static !important;
    min-height: 1.75rem;
    justify-content: flex-start;
    color: var(--ctx-accent) !important;
}

[class*="st-key-card_project_"] button p,
[class*="st-key-card_task_"] button p {
    color: var(--ctx-accent) !important;
    font-weight: 500;
}

[class*="st-key-card_project_"] button::after,
[class*="st-key-card_task_"] button::after {
    content: "";
    position: absolute;
    inset: 0;
    cursor: pointer;
}

.ctx-card {
    display: flex;
    flex-direction: column;
    gap: 0.35rem;
    min-width: 0;
}

.ctx-chip {
    align-self: flex-start;
    display: inline-block;
    padding: 2px 8px;
    border-radius: 999px;
    background: var(--ctx-accent-soft);
    color: #1b5fa8;
    font-size: 0.75rem;
    font-weight: 500;
    line-height: 1.4;
    word-break: keep-all;
    white-space: nowrap;
}

.ctx-card-title {
    font-size: 1.05rem;
    font-weight: 600;
    line-height: 1.35;
    color: var(--ctx-text);
    word-break: keep-all;
    overflow-wrap: anywhere;
}

.ctx-card-event {
    font-size: 0.875rem;
    color: var(--ctx-text);
    line-height: 1.4;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}

.ctx-muted {
    color: var(--ctx-muted);
}

.ctx-kvs {
    display: flex;
    flex-direction: column;
    gap: 0.15rem;
    margin-top: 0.4rem;
    padding-top: 0.6rem;
    border-top: 1px solid var(--ctx-border);
}

.ctx-kv {
    display: flex;
    justify-content: space-between;
    gap: 0.75rem;
    font-size: 0.8125rem;
    color: var(--ctx-muted);
}

.ctx-kv b {
    font-weight: 500;
    color: var(--ctx-text);
    text-align: right;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}

/* 빈 상태 */
.st-key-empty_state {
    border: 1px dashed var(--ctx-border-strong);
    border-radius: 12px;
    background: var(--ctx-bg-soft);
    padding: 2.5rem 1rem;
}

.st-key-empty_state [data-testid="stButton"] {
    display: flex;
    justify-content: center;
}

.ctx-empty {
    text-align: center;
    max-width: 420px;
    margin: 0 auto 0.75rem;
}

.ctx-empty-icon {
    font-size: 2rem;
    line-height: 1;
    margin-bottom: 0.5rem;
}

.ctx-empty-title {
    font-size: 1.05rem;
    font-weight: 600;
    margin-bottom: 0.25rem;
}

.ctx-empty-text {
    font-size: 0.875rem;
    color: var(--ctx-muted);
    word-break: keep-all;
}

/* 프로젝트 허브 */
.ctx-hub-chips {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.5rem;
    margin: 0.25rem 0 1rem;
    color: var(--ctx-muted);
    font-size: 0.875rem;
}

.ctx-info {
    padding-bottom: 0.5rem;
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
    gap: 1rem 1.5rem;
}

.st-key-hub_info_grid {
    padding-bottom: 0.5rem;
}

.st-key-hub_info_grid [data-testid="stHorizontalBlock"] {
    display: grid !important;
    grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
    gap: 1rem 1.5rem;
}

.st-key-hub_info_grid [data-testid="stColumn"] {
    width: auto !important;
    min-width: 0 !important;
    flex: none !important;
}

[class*="st-key-hub_naver_actions_"] {
    gap: 0.25rem 0.75rem !important;
    margin-top: 0.1rem;
}

[class*="st-key-hub_naver_actions_"] button {
    min-height: 1.6rem;
    padding-top: 0;
    padding-bottom: 0;
    font-size: 0.8125rem;
}

[class*="st-key-hub_naver_actions_"] button p {
    font-size: 0.8125rem;
}

.st-key-hub_naver_form_box {
    border-top: 1px solid var(--ctx-border);
    padding-top: 0.75rem;
    margin-top: 0.25rem;
}

.ctx-info-item {
    display: flex;
    flex-direction: column;
    gap: 0.15rem;
    min-width: 0;
}

.ctx-info-label {
    font-size: 0.75rem;
    color: var(--ctx-muted);
}

.ctx-info-value {
    font-size: 0.9375rem;
    font-weight: 500;
    overflow-wrap: anywhere;
    word-break: keep-all;
}

.ctx-task-title {
    font-size: 1.05rem;
    font-weight: 600;
    margin-bottom: 0.25rem;
}

.ctx-task-text {
    font-size: 0.875rem;
    color: var(--ctx-muted);
    line-height: 1.5;
    word-break: keep-all;
}

h1, [data-testid="stCaptionContainer"] {
    overflow: hidden !important;
    text-overflow: ellipsis !important;
}

/* 새 프로젝트 마법사 */
.ctx-steps {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.5rem 0.75rem;
    margin: 0.25rem 0 1.25rem;
}

.ctx-step {
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    font-size: 0.875rem;
    color: var(--ctx-muted);
    white-space: nowrap;
}

.ctx-step-n {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 22px;
    height: 22px;
    border-radius: 999px;
    border: 1px solid var(--ctx-border-strong);
    font-size: 0.75rem;
    font-weight: 600;
    background: var(--ctx-bg);
}

.ctx-step.is-active {
    color: var(--ctx-text);
    font-weight: 600;
}

.ctx-step.is-active .ctx-step-n {
    background: var(--ctx-accent);
    border-color: var(--ctx-accent);
    color: #ffffff;
}

.ctx-step.is-done .ctx-step-n {
    background: var(--ctx-accent-soft);
    border-color: var(--ctx-accent-soft);
    color: #1b5fa8;
}

.ctx-step-line {
    width: 28px;
    height: 1px;
    background: var(--ctx-border-strong);
}

.st-key-card_wizard {
    padding: 0.5rem 0.5rem 0.25rem;
}

.ctx-help {
    font-size: 0.8125rem;
    color: var(--ctx-muted);
    margin: 0 0 0.5rem;
    word-break: keep-all;
}

.ctx-loaded {
    border: 1px solid var(--ctx-border);
    background: var(--ctx-bg-soft);
    border-radius: var(--ctx-radius);
    padding: 0.75rem 1rem;
    margin: 0.25rem 0 1rem;
}

.ctx-loaded-title {
    font-weight: 600;
    margin-bottom: 0.15rem;
    word-break: keep-all;
}

.ctx-loaded-meta {
    font-size: 0.8125rem;
    color: var(--ctx-muted);
    line-height: 1.5;
}

/* 종목 선택 */
.st-key-sport_grid {
    display: grid !important;
    grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
    gap: 0.5rem !important;
}

.st-key-sport_grid button {
    min-height: 2.5rem;
    padding: 0.25rem 0.5rem;
}

.st-key-sport_grid button p {
    word-break: keep-all;
    overflow-wrap: normal;
    white-space: normal;
    text-align: center;
    line-height: 1.3;
    font-size: 0.875rem;
}

.ctx-link a {
    color: var(--ctx-accent);
    text-decoration: none;
}

.ctx-link a:hover {
    text-decoration: underline;
}

/* 사진 분류 */
.ctx-group {
    font-size: 0.75rem;
    font-weight: 600;
    color: var(--ctx-muted);
    margin: 0.75rem 0 0.25rem;
    padding-left: 0.25rem;
}

.ctx-group:first-child {
    margin-top: 0.25rem;
}

[class*="st-key-row_sit_"] {
    flex-wrap: nowrap !important;
    align-items: center !important;
    gap: 0.25rem !important;
    border-radius: 6px;
    padding: 0 0.35rem;
}

[class*="st-key-row_sit_"]:hover {
    background: var(--ctx-bg-soft);
}

[class*="st-key-row_sit_on_"],
[class*="st-key-row_sit_on_"]:hover {
    background: var(--ctx-accent-soft);
}

[class*="st-key-row_sit_"] > :first-child {
    flex: 1 1 auto;
    min-width: 0;
}

[class*="st-key-row_sit_"] > :first-child button {
    width: 100%;
    justify-content: flex-start !important;
    text-align: left;
    color: var(--ctx-text) !important;
}

[class*="st-key-row_sit_"] > :first-child button > div,
[class*="st-key-row_sit_"] > :first-child button [data-testid="stMarkdownContainer"] {
    width: 100%;
    justify-content: flex-start !important;
    text-align: left !important;
}

[class*="st-key-row_sit_"] > * {
    align-self: center !important;
    margin: 0 !important;
}

[class*="st-key-row_sit_"] [data-testid="stMarkdown"],
[class*="st-key-row_sit_"] [data-testid="stMarkdownContainer"] {
    margin: 0 !important;
    padding: 0 !important;
}

[class*="st-key-row_sit_"] button p {
    color: var(--ctx-text) !important;
    font-size: 0.875rem;
    text-align: left;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}

[class*="st-key-row_sit_"] [data-testid="stMarkdownContainer"] p {
    margin: 0;
}

[class*="st-key-row_sit_"] [data-testid="stButton"] button[kind="tertiary"]:hover p {
    color: var(--ctx-accent) !important;
}

.ctx-badge {
    display: inline-block;
    min-width: 1.5rem;
    padding: 1px 8px;
    border-radius: 999px;
    background: var(--ctx-bg-soft);
    border: 1px solid var(--ctx-border);
    color: var(--ctx-muted);
    font-size: 0.75rem;
    font-weight: 500;
    text-align: center;
    line-height: 1.5;
}

[class*="st-key-row_sit_on_"] .ctx-badge {
    background: var(--ctx-bg);
}

.ctx-panel-head {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    margin-bottom: 0.75rem;
}

.ctx-panel-title {
    font-size: 1.05rem;
    font-weight: 600;
    word-break: keep-all;
}

.st-key-empty_photos {
    border: 1px dashed var(--ctx-border-strong);
    border-radius: 12px;
    background: var(--ctx-bg-soft);
    padding: 2.5rem 1rem;
    min-height: 360px;
    justify-content: center;
}

.st-key-empty_photos [data-testid="stButton"] {
    display: flex;
    justify-content: center;
}

.st-key-photo_grid {
    display: grid !important;
    grid-template-columns: repeat(auto-fill, minmax(190px, 1fr));
    gap: 0.75rem !important;
}

[role="dialog"] [data-testid="stImage"] img {
    max-height: 62vh;
    width: auto !important;
    max-width: 100%;
    margin: 0 auto;
    object-fit: contain;
    display: block;
}

[role="dialog"] [data-testid="stImage"] {
    display: flex;
    justify-content: center;
}

/* 사진 검색 */
.st-key-card_search_form {
    padding: 0.5rem 0.5rem 0.25rem;
}

.ctx-field-title {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    font-size: 0.875rem;
    font-weight: 600;
    margin-bottom: 0.4rem;
}

.ctx-field-n {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 20px;
    height: 20px;
    border-radius: 999px;
    background: var(--ctx-accent-soft);
    color: #1b5fa8;
    font-size: 0.75rem;
    font-weight: 700;
}

.ctx-result-head {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.5rem;
    margin: 1.25rem 0 0.5rem;
}

.ctx-result-title {
    font-size: 1.1rem;
    font-weight: 600;
    word-break: keep-all;
}

.ctx-note {
    font-size: 0.8125rem;
    color: var(--ctx-muted);
    margin: 0.25rem 0 1rem;
    word-break: keep-all;
}

.st-key-result_grid {
    display: grid !important;
    grid-template-columns: repeat(auto-fill, minmax(190px, 1fr));
    gap: 0.75rem !important;
}

.st-key-result_grid [data-testid="stImage"] img {
    border-radius: 6px;
}

/* ---- UX 점검 보완 (ui-ux-pro-max 지침) ---- */
:root {
    --ctx-focus: #1b5fa8;
    --ctx-icon-photo: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.6' stroke-linecap='round' stroke-linejoin='round'%3E%3Crect x='3' y='3' width='18' height='18' rx='2'/%3E%3Ccircle cx='9' cy='9' r='2'/%3E%3Cpath d='m21 15-3.1-3.1a2 2 0 0 0-2.8 0L6 21'/%3E%3C/svg%3E");
    --ctx-icon-folder: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.6' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.7-.9l-.8-1.2A2 2 0 0 0 7.9 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z'/%3E%3C/svg%3E");
    --ctx-icon-check: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M20 6 9 17l-5-5'/%3E%3C/svg%3E");
}

/* 키보드 포커스는 항상 보이게 */
.stApp :is(button, a, input, textarea, select, [role="tab"], [role="switch"], [role="checkbox"], [tabindex]):focus-visible {
    outline: 2px solid var(--ctx-focus) !important;
    outline-offset: 2px !important;
}

button { cursor: pointer; }
button:disabled { cursor: not-allowed; }

/* 비활성 기본 버튼: 흰 글씨가 흐린 파랑 위에서 안 읽히던 문제 */
button[data-testid="stBaseButton-primary"]:disabled,
button[kind="primary"]:disabled {
    background-color: #efeeeb;
    border-color: #e2e1dd;
}

button[data-testid="stBaseButton-primary"]:disabled p,
button[kind="primary"]:disabled p {
    color: var(--ctx-muted);
}

/* 터치·클릭 영역: 너무 작은 버튼 키우기 */
.st-key-new_project button,
.st-key-drive_connection [data-testid="stPopover"] button,
.st-key-drive_connection button[data-testid="stPopoverButton"] {
    min-height: 2.5rem;
}

[class*="st-key-hub_naver_actions_"] button,
[class*="st-key-row_sit_"] button {
    min-height: 2.25rem;
}

[data-testid="stAlert"] {
    border-radius: 8px;
    word-break: keep-all;
}

/* 이모지 대신 쓰는 선 아이콘 */
.ctx-empty-icon {
    width: 40px;
    height: 40px;
    margin: 0 auto 0.75rem;
    font-size: 0;
    background-color: var(--ctx-muted);
    -webkit-mask: var(--ctx-icon-photo) center / contain no-repeat;
    mask: var(--ctx-icon-photo) center / contain no-repeat;
}

.ctx-empty-icon.is-folder {
    -webkit-mask-image: var(--ctx-icon-folder);
    mask-image: var(--ctx-icon-folder);
}

.ctx-loaded-title::before {
    content: "";
    display: inline-block;
    width: 1em;
    height: 1em;
    margin-right: 0.4em;
    vertical-align: -0.15em;
    background-color: var(--ctx-accent);
    -webkit-mask: var(--ctx-icon-check) center / contain no-repeat;
    mask: var(--ctx-icon-check) center / contain no-repeat;
}

@media (prefers-reduced-motion: reduce) {
    *, *::before, *::after {
        animation-duration: 0.01ms !important;
        animation-iteration-count: 1 !important;
        transition-duration: 0.01ms !important;
        scroll-behavior: auto !important;
    }
}

/* ---- Notion 스타일 ---- */
:root {
    --ctx-bg-soft: #f7f7f5;
    --ctx-hover: #efefed;
    --ctx-active: #e8e8e5;
    --ctx-border: #ebebe8;
    --ctx-font: "Pretendard Variable", Pretendard, Inter, -apple-system, BlinkMacSystemFont, "Apple SD Gothic Neo", "Malgun Gothic", "Noto Sans KR", system-ui, sans-serif;
}

[data-testid="stHeader"],
[data-testid="stAppHeader"] {
    background: transparent !important;
    border-bottom: none !important;
}

[data-testid="stMainBlockContainer"],
.stMainBlockContainer {
    max-width: 900px !important;
    padding: 4rem 2.5rem 6rem !important;
}

.stMainBlockContainer:has(.ctx-wide) {
    max-width: 1240px !important;
}

h1, [data-testid="stHeading"] h1 {
    font-size: 2.375rem !important;
    font-weight: 700 !important;
    line-height: 1.2 !important;
    letter-spacing: -0.02em !important;
    padding: 0 0 0.75rem !important;
}

/* 사이드바 */
[data-testid="stSidebar"] {
    background: var(--ctx-bg-soft) !important;
    border-right: 1px solid var(--ctx-border);
}

[data-testid="stSidebar"] [data-testid="stSidebarUserContent"],
[data-testid="stSidebar"] [data-testid="stSidebarContent"] > div {
    padding-top: 0.5rem;
}

[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
    gap: 0.125rem;
}

.ctx-side-brand {
    padding: 0.5rem 0.5rem 0.75rem;
    font-size: 0.9375rem;
    font-weight: 700;
    letter-spacing: -0.01em;
    color: var(--ctx-text);
}

.ctx-side-label {
    padding: 0.5rem 0.5rem 0.25rem;
    font-size: 0.75rem;
    font-weight: 600;
    color: var(--ctx-muted);
}

[class*="st-key-side_proj_"] button,
.st-key-side_new_project button {
    width: 100%;
    min-height: 2.25rem;
    padding: 0 0.5rem !important;
    justify-content: flex-start !important;
    border: none !important;
    border-radius: 6px;
    background: transparent;
    color: var(--ctx-text) !important;
}

[class*="st-key-side_proj_"] button p,
.st-key-side_new_project button p {
    width: 100%;
    text-align: left;
    font-size: 0.875rem;
    font-weight: 500;
    color: var(--ctx-text) !important;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}

.st-key-side_new_project button p {
    color: var(--ctx-muted) !important;
    font-weight: 400;
}

[class*="st-key-side_proj_"] button:hover:not(:disabled),
.st-key-side_new_project button:hover:not(:disabled) {
    background: var(--ctx-hover) !important;
    color: var(--ctx-text) !important;
}

[class*="st-key-side_proj_on_"] button {
    background: var(--ctx-active) !important;
}

[class*="st-key-side_proj_on_"] button p,
[class*="st-key-side_proj_cur_"] button p {
    font-weight: 600;
}

[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] {
    min-height: 2.25rem;
    padding: 0 0.5rem 0 1.5rem;
    border-radius: 6px;
    color: var(--ctx-muted);
    text-decoration: none;
}

[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] p {
    font-size: 0.875rem;
    color: inherit;
}

[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:hover {
    background: var(--ctx-hover);
    color: var(--ctx-text);
}

[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][aria-current="page"] {
    background: var(--ctx-active);
    color: var(--ctx-text);
    font-weight: 600;
}

/* 버튼: 기본은 조용하게 */
button[data-testid="stBaseButton-secondary"],
button[kind="secondary"] {
    background: transparent;
    border: 1px solid var(--ctx-border);
    color: var(--ctx-text);
}

button[data-testid="stBaseButton-secondary"]:hover:not(:disabled),
button[kind="secondary"]:hover:not(:disabled) {
    background: var(--ctx-hover);
    border-color: var(--ctx-border);
}

button[data-testid="stBaseButton-tertiary"]:hover:not(:disabled),
button[kind="tertiary"]:hover:not(:disabled) {
    background: var(--ctx-hover);
    color: var(--ctx-text);
}

/* 프로젝트 속성 행 */
.st-key-hub_props {
    gap: 0 !important;
    margin: 0.25rem 0 1.5rem;
}

[class*="st-key-prop_"] {
    flex-wrap: nowrap !important;
    align-items: center !important;
    gap: 0.5rem !important;
    min-height: 2.5rem;
    margin: 0 -0.5rem;
    padding: 0 0.5rem;
    border-radius: 6px;
}

[class*="st-key-prop_"]:hover {
    background: var(--ctx-bg-soft);
}

[class*="st-key-prop_"] > :first-child {
    flex: 0 0 140px;
    width: 140px;
}

[class*="st-key-prop_"] [data-testid="stMarkdownContainer"] p {
    margin: 0;
}

.ctx-prop-label {
    font-size: 0.875rem;
    color: var(--ctx-muted);
}

.ctx-prop-value {
    font-size: 0.9375rem;
    color: var(--ctx-text);
    overflow-wrap: anywhere;
}

[class*="st-key-hub_naver_actions_"] {
    margin: 0 !important;
}

[class*="st-key-hub_naver_actions_"] button {
    min-height: 2rem;
    padding: 0 0.5rem !important;
    border-radius: 6px;
    font-size: 0.8125rem;
    color: var(--ctx-muted);
}

/* 프로젝트 목록, 사진 카드: 갤러리 카드 */
[class*="st-key-card_project_"],
[class*="st-key-card_photo_"],
.st-key-card_hub_info {
    border: 1px solid var(--ctx-border) !important;
    border-radius: 6px !important;
    box-shadow: none !important;
    transition: box-shadow 0.15s ease, background-color 0.15s ease;
}

[class*="st-key-card_project_"]:hover,
[class*="st-key-card_photo_"]:hover {
    box-shadow: 0 2px 10px rgba(15, 15, 15, 0.08) !important;
    background-color: var(--ctx-bg) !important;
}

[class*="st-key-card_project_"] button,
[class*="st-key-card_project_"] button p {
    color: var(--ctx-muted) !important;
    font-size: 0.8125rem;
}

.ctx-chip {
    background: var(--ctx-hover);
    color: var(--ctx-text);
    border-radius: 4px;
}

.st-key-project_grid {
    grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
}

.st-key-photo_grid {
    grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
    gap: 1rem !important;
}

[class*="st-key-card_photo_"] {
    padding: 0 !important;
    overflow: hidden;
    gap: 0.5rem !important;
}

[class*="st-key-card_photo_"] [data-testid="stImage"] img {
    width: 100%;
    aspect-ratio: 4 / 3;
    object-fit: cover;
    border-radius: 0;
}

[class*="st-key-card_photo_"] > [data-testid="stElementContainer"]:not(:first-child) {
    padding: 0 0.75rem;
}

[class*="st-key-card_photo_"] > [data-testid="stElementContainer"]:last-child {
    padding-bottom: 0.5rem;
}

[class*="st-key-card_photo_"] [data-testid="stCaptionContainer"] {
    font-size: 0.8125rem;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}

[class*="st-key-card_photo_"] button {
    min-height: 2rem;
    padding: 0 0.5rem;
    font-size: 0.8125rem;
}

[class*="st-key-card_photo_"] button[kind="primary"],
[role="dialog"] button[kind="primary"] {
    background: var(--ctx-accent-soft);
    border-color: var(--ctx-accent-soft);
    color: #1b5fa8;
}

[class*="st-key-card_photo_"] button[kind="primary"] p,
[role="dialog"] button[kind="primary"] p {
    color: #1b5fa8;
}

/* 표 */
[data-testid="stDataFrame"],
[data-testid="stDataEditor"] {
    border: 1px solid var(--ctx-border);
    border-radius: 6px;
    overflow: hidden;
}

/* 단계 표시와 칩은 회색 톤으로 */
.ctx-step.is-active .ctx-step-n {
    background: var(--ctx-text);
    border-color: var(--ctx-text);
}

.ctx-step.is-done .ctx-step-n,
.ctx-field-n {
    background: var(--ctx-hover);
    border-color: var(--ctx-hover);
    color: var(--ctx-text);
}

[class*="st-key-row_sit_on_"],
[class*="st-key-row_sit_on_"]:hover {
    background: var(--ctx-active);
}

.st-key-drive_connection [data-testid="stPopover"] button,
.st-key-drive_connection button[data-testid="stPopoverButton"] {
    border-color: var(--ctx-border);
    border-radius: 6px;
}
/* 사이드바 보정 */
[class*="st-key-side_proj_"] button > div,
.st-key-side_new_project button > div,
[class*="st-key-side_proj_"] [data-testid="stMarkdownContainer"],
.st-key-side_new_project [data-testid="stMarkdownContainer"] {
    width: 100%;
    justify-content: flex-start !important;
    text-align: left !important;
}

.ctx-side-brand,
.ctx-side-label {
    display: block;
    line-height: 1.5;
}

[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {
    margin: 0;
}

.ctx-prop-value {
    font-weight: 400;
}

[class*="st-key-hub_naver_actions_"] {
    align-items: center !important;
}

[class*="st-key-hub_naver_actions_"] > * {
    margin: 0 !important;
    align-self: center !important;
}
[class*="st-key-prop_"] > [data-testid="stLayoutWrapper"] {
    width: auto !important;
    flex: 0 0 auto;
    align-self: center;
}

[class*="st-key-card_photo_"] > [data-testid="stLayoutWrapper"] {
    padding: 0 0.75rem;
}
/* ---- Contexta 톤 (쿨 뉴트럴 + 딥 블루) ---- */
:root {
    --ctx-bg-soft: #f4f5f7;
    --ctx-hover: #eaecf0;
    --ctx-active: #e3e7ef;
    --ctx-border: #e4e7ec;
    --ctx-border-strong: #cdd2db;
    --ctx-text: #1d2330;
    --ctx-muted: #5b6475;
    --ctx-accent: #1f5fd6;
    --ctx-accent-hover: #184cb0;
    --ctx-accent-soft: #e8effc;
    --ctx-focus: #1f5fd6;
    --ctx-sidebar-bg: #f3f5f8;
}

h1, [data-testid="stHeading"] h1 {
    font-size: 2rem !important;
    font-weight: 700 !important;
    letter-spacing: -0.03em !important;
    padding: 0 0 0.375rem !important;
}

.ctx-subtitle {
    margin: 0 0 1.25rem;
    font-size: 0.9375rem;
    color: var(--ctx-muted);
}

/* 사이드바: 쿨 슬레이트 */
[data-testid="stSidebar"] {
    background: var(--ctx-sidebar-bg) !important;
    border-right: 1px solid #dfe3ea;
}

.ctx-side-brand {
    font-size: 1rem;
    font-weight: 600;
    letter-spacing: -0.035em;
    color: var(--ctx-text);
}

[class*="st-key-side_proj_"] button {
    position: relative;
}

[class*="st-key-side_proj_on_"] button,
[class*="st-key-side_proj_cur_"] button {
    background: var(--ctx-active) !important;
}

[class*="st-key-side_proj_on_"] button::before,
[class*="st-key-side_proj_cur_"] button::before {
    content: "";
    position: absolute;
    left: 0;
    top: 0.45rem;
    bottom: 0.45rem;
    width: 3px;
    border-radius: 0 3px 3px 0;
    background: var(--ctx-accent);
}

/* 속성 라벨 */
.ctx-prop-label {
    font-size: 0.8125rem;
    font-weight: 500;
    letter-spacing: 0.02em;
    color: var(--ctx-muted);
}

/* 카드: 조금 더 둥글게, 호버 그림자 */
[class*="st-key-card_project_"],
[class*="st-key-card_photo_"],
.st-key-card_hub_info,
.st-key-card_naver_photos {
    border-radius: 10px !important;
    border-color: var(--ctx-border) !important;
    transition: box-shadow 0.18s ease, border-color 0.18s ease;
}

[class*="st-key-card_project_"]:hover,
[class*="st-key-card_photo_"]:hover {
    box-shadow: 0 6px 18px rgba(29, 35, 48, 0.09) !important;
}

[data-testid="stDataFrame"],
[data-testid="stDataEditor"] {
    border-radius: 8px;
}

/* 프로젝트 상세: 진입 카드 */
.st-key-hub_entries {
    margin: 0.5rem 0 1.75rem;
}

.st-key-hub_entries [data-testid="stPageLink-NavLink"] {
    display: flex;
    align-items: center;
    min-height: 4rem;
    padding: 0 1.25rem;
    border: 1px solid var(--ctx-border);
    border-radius: 10px;
    background: var(--ctx-bg);
    text-decoration: none;
    transition: box-shadow 0.18s ease, border-color 0.18s ease;
}

.st-key-hub_entries [data-testid="stPageLink-NavLink"] p {
    font-size: 1.0625rem;
    font-weight: 600;
    letter-spacing: -0.01em;
    color: var(--ctx-text);
}

.st-key-hub_entries [data-testid="stPageLink-NavLink"]:hover {
    border-color: #c9d4ea;
    box-shadow: 0 6px 18px rgba(29, 35, 48, 0.09);
}

.st-key-hub_entries [data-testid="stPageLink-NavLink"]:hover p {
    color: var(--ctx-accent);
}

/* 경로 표시 */
.st-key-ctx_breadcrumb {
    gap: 0.375rem !important;
    align-items: center !important;
    margin: 0 0 0.25rem;
}

.st-key-ctx_breadcrumb [data-testid="stPageLink-NavLink"] {
    min-height: 1.75rem;
    padding: 0 0.25rem;
    border-radius: 4px;
    text-decoration: none;
}

.st-key-ctx_breadcrumb [data-testid="stPageLink-NavLink"] p {
    font-size: 0.875rem;
    color: var(--ctx-muted);
}

.st-key-ctx_breadcrumb [data-testid="stPageLink-NavLink"]:hover p {
    color: var(--ctx-accent);
}

.ctx-crumb-sep,
.ctx-crumb-current {
    font-size: 0.875rem;
    color: var(--ctx-muted);
}

.ctx-crumb-current {
    color: var(--ctx-text);
    font-weight: 500;
}

[class*="st-key-card_photo_"] button[kind="primary"],
[role="dialog"] button[kind="primary"] {
    color: var(--ctx-accent);
}

[class*="st-key-card_photo_"] button[kind="primary"] p,
[role="dialog"] button[kind="primary"] p {
    color: var(--ctx-accent);
}
/* 네이버 경기 행: 마크다운의 -16px 아래 여백 때문에 링크가 버튼보다 내려가던 문제 */
[class*="st-key-prop_"] [data-testid="stMarkdownContainer"] {
    margin-bottom: 0 !important;
}

[class*="st-key-prop_"] [data-testid="stMarkdownContainer"] > div {
    margin-bottom: 0 !important;
}

/* 진입 카드: 제목 왼쪽 정렬 */
.st-key-hub_entries [data-testid="stPageLink-NavLink"] {
    justify-content: flex-start !important;
}

.st-key-hub_entries [data-testid="stPageLink-NavLink"] > span,
.st-key-hub_entries [data-testid="stPageLink-NavLink"] [data-testid="stMarkdownContainer"] {
    width: 100%;
    justify-content: flex-start !important;
    text-align: left !important;
}
/* 사이드바 워드마크 = 홈(프로젝트 목록) 링크 */
.st-key-side_brand {
    margin: 0 0 0.25rem;
}

.st-key-side_brand button,
.st-key-side_brand button:hover:not(:disabled),
.st-key-side_brand button:active:not(:disabled),
.st-key-side_brand button:focus:not(:focus-visible) {
    min-height: 2.25rem;
    padding: 0.25rem 0.5rem !important;
    border: none !important;
    background: transparent !important;
    color: var(--ctx-text) !important;
    justify-content: flex-start !important;
}

.st-key-side_brand button p {
    font-size: 1rem;
    font-weight: 600;
    letter-spacing: -0.035em;
    color: var(--ctx-text) !important;
    text-decoration: none !important;
}

.st-key-side_brand button:hover:not(:disabled) p {
    color: var(--ctx-accent) !important;
}
/* 캡션: Streamlit 기본 투명도 0.6 때문에 흐리던 글자 */
[data-testid="stCaptionContainer"] {
    opacity: 1 !important;
}

[data-testid="stCaptionContainer"] * {
    opacity: 1 !important;
}

/* 업로드 안내(200MB per file) 글자 */
[data-testid="stFileUploaderDropzoneInstructions"] *,
[data-testid="stFileUploaderDropzoneInstructions"] {
    color: var(--ctx-muted) !important;
}

/* 하이라이트 별 버튼: 클릭 영역 너비 16px → 24px 이상 */
[class*="st-key-star_"] button {
    min-width: 1.75rem;
}
</style>
"""


def inject_theme() -> None:
    st.markdown(_THEME_STYLE, unsafe_allow_html=True)
