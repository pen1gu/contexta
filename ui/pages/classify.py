"""사진 분류 화면: 상황 목록, 사진 격자, 선수 명단."""

from __future__ import annotations

import logging
from html import escape

import pandas as pd
import streamlit as st

from contexta.auth import (
    CredentialsMissingError,
    DriveLoginRequiredError,
    InsufficientScopeError,
    access_token,
)
from contexta.drive import download_thumbnails
from ui.auto_classify import auto_classify_project, parse_clock_time, summary_text
from ui.drive_connection import saved_drive_session
from ui.naver_photo_import import load_game_summary

from ui.classify_model import (
    ClassifiedPhoto,
    Situation,
    build_situations,
    classified_counts,
    find_situation,
    group_situations,
    photos_for,
    toggle_member,
)
from ui.mock_data import find_sport
from ui.naver_sports import load_game, roster_people
from ui.projects import (
    Project,
    find_project,
    save_imported_game,
    save_auto_classification,
    save_roster,
    update_event_info,
    update_selection,
    update_source_folder,
)
from ui.roster_rows import roster_from_rows, roster_rows
from ui.routing import home_page
from ui.wizard import NAVER_URL_EXAMPLE, folder_id_from_input

_SITUATION_KEY = "classify_situation"
_PICKS_KEY = "classify_picks"
_LARGE_KEY = "classify_large_index"
_THUMBS_KEY = "classify_thumbnails"
_AUTO_FLASH_KEY = "auto_classify_flash"

logger = logging.getLogger(__name__)


def render() -> None:
    project = _current_project()
    if project is None:
        _go_home()
        return
    st.title("사진 분류")
    sport = find_sport(project.sport_id)
    sport_name = sport.name if sport is not None else "종목을 찾지 못했습니다."
    st.caption(f"{project.name} · {sport_name}")
    photos_tab, roster_tab = st.tabs(["상황별 사진", "선수 명단"])
    with photos_tab:
        _render_workspace(project)
    with roster_tab:
        _render_roster(project)


def _current_project() -> Project | None:
    project_id = st.session_state.get("active_project_id")
    if not isinstance(project_id, str):
        return None
    return find_project(project_id)


def _go_home() -> None:
    target = home_page()
    if target is None:
        st.error("이동할 화면을 찾지 못했습니다.")
        return
    st.switch_page(target)


def _render_auto_classify(project: Project) -> None:
    flash = st.session_state.pop(_AUTO_FLASH_KEY, None)
    with st.container(horizontal=True, vertical_alignment="center", key="auto_classify_bar"):
        clicked = st.button(
            "자동 분류",
            key="auto_classify",
            type="primary",
            disabled=not project.source_folder_id,
            help="드라이브 사진 폴더(하위 폴더 포함)를 촬영 시각과 네이버 캡션으로 상황별로 나눕니다. 사진은 읽기만 하고 바꾸지 않습니다.",
        )
        if not project.source_folder_id:
            st.caption("사진 폴더를 연결하면 자동 분류를 쓸 수 있어요.")
    if clicked:
        _run_auto_classify(project)
    if isinstance(flash, str):
        st.success(flash)
    elif project.auto_summary:
        st.caption(project.auto_summary)


def _run_auto_classify(project: Project) -> None:
    bar = st.progress(0.0, text="드라이브 사진 목록을 읽는 중")
    try:
        service, _ = saved_drive_session()
        kickoff = None
        if project.naver_game_url:
            try:
                kickoff = parse_clock_time(load_game_summary(project.naver_game_url).kickoff)
            except RuntimeError as error:
                st.warning(f"킥오프 시간을 읽지 못해 직접 촬영한 사진은 분류하지 못합니다. {error}")

        def on_progress(done: int, total: int) -> None:
            bar.progress(min(1.0, done / total) if total else 1.0, text=f"사진 분류 중 {done}/{total}")

        photos, summary = auto_classify_project(service, project, kickoff, progress=on_progress)
        text = summary_text(summary)
        save_auto_classification(project.project_id, photos, text)
    except (DriveLoginRequiredError, InsufficientScopeError, CredentialsMissingError) as error:
        bar.empty()
        st.error(str(error))
        return
    except Exception as error:
        bar.empty()
        logger.exception("자동 분류 실패")
        st.error(f"자동 분류에 실패했습니다: {error}")
        return
    st.session_state.pop(_THUMBS_KEY, None)
    st.session_state[_AUTO_FLASH_KEY] = text
    st.rerun()


def _thumbnail_sources(photos: tuple[ClassifiedPhoto, ...]) -> dict[str, bytes]:
    """비공개 파일의 썸네일은 로그인으로만 받을 수 있어서, 저장된 로그인으로 받아 세션에 둔다."""
    cache = st.session_state.setdefault(_THUMBS_KEY, {})
    missing = [(photo.file_id, photo.thumbnail_url) for photo in photos if photo.file_id not in cache and photo.thumbnail_url]
    if missing:
        try:
            _, credentials = saved_drive_session()
            downloaded = download_thumbnails(missing, access_token(credentials))
        except Exception:
            logger.exception("썸네일을 받지 못했습니다.")
            downloaded = {}
        for file_id, payload in downloaded.items():
            if isinstance(payload, bytes) and payload:
                cache[file_id] = payload
    return cache


def _show_photo(photo: ClassifiedPhoto, thumbs: dict[str, bytes]) -> None:
    payload = thumbs.get(photo.file_id)
    if payload:
        st.image(payload, width="stretch")
    else:
        st.caption("미리보기를 불러오지 못했습니다. '자동 분류'를 다시 누르면 갱신됩니다.")


def _render_workspace(project: Project) -> None:
    _render_auto_classify(project)
    only_highlights = False
    if project.timeline:
        only_highlights = st.toggle(
            "하이라이트만 보기",
            value=bool(project.highlight_ids),
            key="classify_only_highlights",
            help="별표(★)로 하이라이트 표시한 경기 상황만 목록에 보여 줍니다.",
        )
    situations = build_situations(
        project, classified_counts(project), only_highlights=only_highlights
    )
    selected = find_situation(situations, st.session_state.get(_SITUATION_KEY))
    list_column, photo_column = st.columns([1, 2.2], gap="large")
    with list_column:
        _render_situation_list(project, situations, selected)
    with photo_column:
        _render_photo_panel(project, selected)


def _render_situation_list(
    project: Project, situations: tuple[Situation, ...], selected: Situation
) -> None:
    index = 0
    with st.container(height=560, border=True, key="card_situations"):
        for group, items in group_situations(situations):
            st.markdown(f'<div class="ctx-group">{escape(group)}</div>', unsafe_allow_html=True)
            for situation in items:
                index += 1
                active = situation.situation_id == selected.situation_id
                row_key = f"row_sit_{'on' if active else 'off'}_{index}"
                with st.container(horizontal=True, vertical_alignment="center", key=row_key):
                    if st.button(
                        situation.label,
                        key=f"situation_{situation.situation_id}",
                        type="tertiary",
                    ):
                        st.session_state[_SITUATION_KEY] = situation.situation_id
                        st.rerun()
                    if situation.situation_id.startswith("event:"):
                        _render_star(project, situation)
                    st.markdown(
                        f'<span class="ctx-badge">{situation.count}</span>',
                        unsafe_allow_html=True,
                    )


def _render_star(project: Project, situation: Situation) -> None:
    event_id = situation.situation_id.removeprefix("event:")
    if st.button(
        "★" if situation.highlight else "☆",
        key=f"star_{event_id}",
        type="tertiary",
        help="하이라이트 해제" if situation.highlight else "하이라이트로 표시",
    ):
        update_selection(
            project.project_id,
            toggle_member(project.highlight_ids, event_id),
            project.selected_people,
        )
        st.rerun()


def _render_photo_panel(project: Project, situation: Situation) -> None:
    photos = photos_for(project, situation)
    count = len(photos) if photos else situation.count
    st.markdown(
        '<div class="ctx-panel-head">'
        f'<span class="ctx-panel-title">{escape(situation.label)}</span>'
        f'<span class="ctx-badge">{count}</span></div>',
        unsafe_allow_html=True,
    )
    if not photos:
        _render_empty_photos(project)
        return
    _render_photo_grid(situation, photos)


def _render_empty_photos(project: Project) -> None:
    with st.container(key="empty_photos"):
        st.markdown(
            '<div class="ctx-empty"><div class="ctx-empty-icon is-photo" role="img" aria-label="사진 없음"></div>'
            f'<div class="ctx-empty-title">{"이 상황에 분류된 사진이 없어요" if project.auto_summary else "아직 분류된 사진이 없어요"}</div>'
            '<div class="ctx-empty-text">위의 \'자동 분류\'를 누르면 드라이브 사진을 촬영 시각과 네이버 캡션으로 '
            "상황별로 나눕니다. 분류가 끝나면 이 자리에 사진이 모이고, 크게 보면서 베스트컷을 고를 수 있어요.</div></div>",
            unsafe_allow_html=True,
        )
        if project.source_folder_id:
            folder_id = escape(project.source_folder_id, quote=True)
            st.markdown(
                '<div class="ctx-empty-text ctx-link" style="text-align:center">프로젝트 사진 폴더: '
                f'<a href="https://drive.google.com/drive/folders/{folder_id}" target="_blank" '
                'rel="noopener noreferrer">드라이브에서 열기</a></div>',
                unsafe_allow_html=True,
            )
            return
        st.markdown(
            '<div class="ctx-empty-text" style="text-align:center">'
            "사진이 들어 있는 드라이브 폴더를 연결해 두면 분류 때 그 폴더를 사용합니다.</div>",
            unsafe_allow_html=True,
        )
        folder_text = st.text_input(
            "드라이브 폴더 링크 또는 ID",
            key="classify_folder",
            placeholder="https://drive.google.com/drive/folders/... 또는 폴더 ID",
        )
        if st.button("폴더 연결", key="classify_folder_save", type="secondary", disabled=not folder_text.strip()):
            try:
                update_source_folder(project.project_id, folder_id_from_input(folder_text))
            except (RuntimeError, ValueError) as error:
                st.error(str(error))
                return
            st.rerun()


def _picks() -> dict[str, tuple[str, ...]]:
    picks = st.session_state.get(_PICKS_KEY)
    if not isinstance(picks, dict):
        picks = {"selected": (), "best": ()}
        st.session_state[_PICKS_KEY] = picks
    return picks


def _toggle_pick(kind: str, file_id: str) -> None:
    picks = _picks()
    picks[kind] = toggle_member(picks.get(kind, ()), file_id)


def _step_large(delta: int, count: int) -> None:
    current = st.session_state.get(_LARGE_KEY, 0)
    st.session_state[_LARGE_KEY] = (current + delta) % count


def _render_photo_grid(situation: Situation, photos: tuple[ClassifiedPhoto, ...]) -> None:
    picks = _picks()
    chosen = picks.get("selected", ())
    best = picks.get("best", ())
    st.caption(f"{len(photos)}장 · 선택 {len(chosen)}장 · 베스트컷 {len(best)}장")
    thumbs = _thumbnail_sources(photos)
    with st.container(key="photo_grid"):
        for index, photo in enumerate(photos):
            with st.container(border=True, key=f"card_photo_{index}"):
                _show_photo(photo, thumbs)
                st.caption(photo.name)
                with st.container(horizontal=True):
                    st.button(
                        "선택됨" if photo.file_id in chosen else "선택",
                        key=f"pick_{situation.situation_id}_{index}",
                        type="primary" if photo.file_id in chosen else "secondary",
                        on_click=_toggle_pick,
                        args=("selected", photo.file_id),
                    )
                    st.button(
                        "베스트컷",
                        icon=":material/star:" if photo.file_id in best else ":material/star_outline:",
                        key=f"best_{situation.situation_id}_{index}",
                        type="primary" if photo.file_id in best else "secondary",
                        on_click=_toggle_pick,
                        args=("best", photo.file_id),
                    )
                if st.button("크게 보기", key=f"zoom_{situation.situation_id}_{index}", type="tertiary"):
                    st.session_state[_LARGE_KEY] = index
                    _large_view(photos)


@st.dialog("크게 보기", width="large")
def _large_view(photos: tuple[ClassifiedPhoto, ...]) -> None:
    index = st.session_state.get(_LARGE_KEY, 0) % len(photos)
    photo = photos[index]
    picks = _picks()
    _show_photo(photo, _thumbnail_sources((photo,)))
    st.caption(f"{index + 1} / {len(photos)} · {photo.name}")
    with st.container(horizontal=True):
        st.button("이전", key="large_prev", icon=":material/arrow_back:", on_click=_step_large, args=(-1, len(photos)))
        st.button("다음", key="large_next", icon=":material/arrow_forward:", on_click=_step_large, args=(1, len(photos)))
        st.button(
            "선택됨" if photo.file_id in picks["selected"] else "선택",
            key="large_pick",
            type="primary" if photo.file_id in picks["selected"] else "secondary",
            on_click=_toggle_pick,
            args=("selected", photo.file_id),
        )
        st.button(
            "베스트컷",
            icon=":material/star:" if photo.file_id in picks["best"] else ":material/star_outline:",
            key="large_best",
            type="primary" if photo.file_id in picks["best"] else "secondary",
            on_click=_toggle_pick,
            args=("best", photo.file_id),
        )


def _render_roster(project: Project) -> None:
    flash = st.session_state.pop("classify_flash", None)
    if isinstance(flash, str):
        st.success(flash)
    if project.naver_game_url:
        st.caption("네이버 경기 라인업에서 채운 명단입니다. 표를 고친 뒤 '명단 저장'을 눌러 주세요.")
        if st.button("네이버에서 다시 불러오기", key="naver_reload", type="tertiary"):
            _import_game(project, project.naver_game_url)
        st.caption("다시 불러오면 표에서 고친 내용은 덮어쓰고, 직접 추가한 선수는 유지합니다.")
    else:
        with st.expander("네이버 경기 링크로 명단 채우기", expanded=not project.roster):
            url = st.text_input(
                "네이버 경기 링크",
                key="classify_naver_url",
                placeholder=NAVER_URL_EXAMPLE,
            )
            if st.button("불러오기", key="classify_naver_fetch", type="secondary", disabled=not url.strip()):
                _import_game(project, url.strip(), attach=True)
    if not project.roster:
        st.info("명단이 비어 있습니다. 표 아래 + 를 눌러 한 줄씩 추가하거나 네이버 경기에서 불러오세요.")
    rows = roster_rows(project.roster, project.selected_people)
    frame = pd.DataFrame(
        {
            "person_id": pd.Series([row["person_id"] for row in rows], dtype="object"),
            "team": pd.Series([row["team"] for row in rows], dtype="object"),
            "number": pd.Series([row["number"] for row in rows], dtype="object"),
            "name": pd.Series([row["name"] for row in rows], dtype="object"),
            "selected": pd.Series([row["selected"] for row in rows], dtype="bool"),
        }
    )
    token = st.session_state.get("roster_token", 0)
    edited = st.data_editor(
        frame,
        key=f"roster_editor_{token}",
        num_rows="dynamic",
        hide_index=True,
        width="stretch",
        column_config={
            "person_id": None,
            "team": st.column_config.TextColumn("팀", width="medium"),
            "number": st.column_config.TextColumn("등번호", width="small", max_chars=3),
            "name": st.column_config.TextColumn("이름", width="medium"),
            "selected": st.column_config.CheckboxColumn("촬영 대상", default=False),
        },
    )
    if st.button("명단 저장", key="roster_save", type="primary"):
        _save_roster(project, edited)


def _save_roster(project: Project, edited: pd.DataFrame) -> None:
    try:
        people, selected = roster_from_rows(edited.to_dict("records"))
        save_roster(project.project_id, people, selected)
    except RuntimeError as error:
        st.error(str(error))
        return
    st.session_state.roster_token = st.session_state.get("roster_token", 0) + 1
    st.session_state.classify_flash = f"선수 {len(people)}명을 저장했습니다."
    st.rerun()


def _import_game(project: Project, url: str, *, attach: bool = False) -> None:
    try:
        with st.spinner("경기 정보를 불러오는 중입니다."):
            game = load_game(url)
        if attach:
            update_event_info(
                project.project_id,
                event_title=None if project.event_title else (game.event_title or None),
                event_date=None if project.event_date else (game.event_date or None),
                naver_game_url=url,
            )
        save_imported_game(
            project.project_id,
            project.timeline or game.timeline,
            project.highlight_ids or game.highlight_ids,
            roster_people(game),
        )
    except RuntimeError as error:
        st.error(str(error))
        st.caption(
            f"링크는 이런 모양이어야 합니다: {NAVER_URL_EXAMPLE} "
            "맞는데도 안 되면 표에 직접 입력해 주세요."
        )
        return
    st.session_state.roster_token = st.session_state.get("roster_token", 0) + 1
    st.session_state.classify_flash = f"선수 {len(roster_people(game))}명을 네이버 라인업에서 불러왔습니다."
    st.rerun()
