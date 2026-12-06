"""사진 검색: 선수를 고르고 기준 사진으로 드라이브 폴더에서 찾는다."""

from __future__ import annotations

import logging
import os
from html import escape

import streamlit as st
from google.auth.exceptions import RefreshError

from contexta.auth import (
    CredentialsMissingError,
    build_drive_service,
    ensure_credentials_file,
    load_credentials,
    refresh_access_token,
    CREDENTIALS_PATH,
)
from contexta.face import ImageDecodeError, NoFaceError, extract_reference, prepare_models
from contexta.scan import MatchThumbnail, ScanResult, scan_folder

from ui.mock_data import find_sport
from ui.projects import Project, find_project, update_source_folder
from ui.routing import home_page
from ui.search_model import MANUAL_CHOICE, player_choices, result_label, search_error
from ui.wizard import folder_id_from_input

logger = logging.getLogger(__name__)

_RESULT_KEY = "search_result"
_META_KEY = "search_result_meta"


def render() -> None:
    project = _current_project()
    if project is None:
        _go_home()
        return
    st.title("사진 검색")
    sport = find_sport(project.sport_id)
    sport_name = sport.name if sport is not None else "종목을 찾지 못했습니다."
    st.caption(f"{project.name} · {sport_name}")
    _render_google_status()
    label, uploaded, folder_input, save_folder = _render_form(project)
    error = search_error(label, uploaded is not None, folder_input)
    if st.button("검색 시작", key="search_start", type="primary", disabled=bool(error)):
        if uploaded is not None:
            _run_search(project, label, uploaded.getvalue(), folder_input, save_folder)
    if error:
        st.caption(error)
    meta = st.session_state.get(_META_KEY)
    result = st.session_state.get(_RESULT_KEY)
    if (
        isinstance(meta, dict)
        and meta.get("project_id") == project.project_id
        and isinstance(result, ScanResult)
    ):
        _render_result(project, str(meta.get("label") or ""), result)


def _render_form(project: Project) -> tuple[str, object, str, bool]:
    with st.container(border=True, key="card_search_form"):
        player_column, photo_column, folder_column = st.columns(3, gap="large")
        with player_column:
            label = _render_player_picker(project)
        with photo_column:
            st.markdown(_field_title(2, "기준 사진"), unsafe_allow_html=True)
            uploaded = st.file_uploader(
                "기준 사진",
                type=["jpg", "jpeg", "png", "webp"],
                help="얼굴이 잘 보이는 사진을 업로드하세요 (최대 200MB)",
                label_visibility="collapsed",
            )
            if uploaded is not None:
                st.image(uploaded, width=120)
        with folder_column:
            st.markdown(_field_title(3, "사진 폴더"), unsafe_allow_html=True)
            folder_input = st.text_input(
                "폴더 ID 또는 URL",
                value=project.source_folder_id or os.environ.get("DRIVE_FOLDER_ID", ""),
                placeholder="https://drive.google.com/drive/folders/... 또는 폴더 ID",
                key=f"folder_id_{project.project_id}",
                help="구글 드라이브 폴더 ID 또는 전체 URL을 입력하세요",
                label_visibility="collapsed",
            )
            save_folder = _render_folder_hint(project, folder_input)
    return label, uploaded, folder_input, save_folder


def _field_title(number: int, text: str) -> str:
    return f'<div class="ctx-field-title"><span class="ctx-field-n">{number}</span>{text}</div>'


def _render_player_picker(project: Project) -> str:
    st.markdown(_field_title(1, "찾을 선수"), unsafe_allow_html=True)
    choices = player_choices(project.roster)
    labels = {choice.choice_id: choice.label for choice in choices}
    choice_id = st.selectbox(
        "선수",
        options=[choice.choice_id for choice in choices],
        format_func=lambda value: labels[value],
        key=f"search_player_{project.project_id}",
        label_visibility="collapsed",
    )
    manual_name = ""
    if choice_id == MANUAL_CHOICE:
        manual_name = st.text_input(
            "선수 이름",
            key=f"search_manual_{project.project_id}",
            placeholder="결과에 붙일 이름",
            label_visibility="collapsed",
        )
        if not project.roster:
            st.caption("사진 분류의 '선수 명단'에 선수를 넣어 두면 여기서 바로 고를 수 있어요.")
    return result_label(project.roster, choice_id, manual_name)


def _render_folder_hint(project: Project, folder_input: str) -> bool:
    try:
        folder_id = folder_id_from_input(folder_input)
    except ValueError:
        return False
    if not folder_id:
        return False
    if folder_id == project.source_folder_id:
        st.caption("프로젝트에 연결된 폴더입니다.")
        return False
    return st.checkbox(
        "이 폴더를 프로젝트의 사진 폴더로 저장",
        value=not project.source_folder_id,
        key=f"search_save_folder_{project.project_id}",
    )


def _run_search(
    project: Project, label: str, image_bytes: bytes, folder_input: str, save_folder: bool
) -> None:
    folder_id = folder_id_from_input(folder_input)
    if save_folder:
        try:
            update_source_folder(project.project_id, folder_id)
        except RuntimeError as error:
            st.warning(f"폴더를 프로젝트에 저장하지 못했습니다. {error}")
    st.session_state.pop(_RESULT_KEY, None)
    st.session_state.pop(_META_KEY, None)
    head = st.empty()
    progress = st.progress(0.0, text="모델 준비 중")
    grid = st.container(key="result_grid")
    found: list[MatchThumbnail] = []

    def show_head(searching: bool) -> None:
        state = "찾는 중" if searching else "검색 완료"
        head.markdown(
            f'<div class="ctx-result-head"><span class="ctx-result-title">{escape(label)}</span>'
            f'<span class="ctx-badge">{len(found)}</span>'
            f'<span class="ctx-note" style="margin:0">{state}</span></div>',
            unsafe_allow_html=True,
        )

    def on_match(match: MatchThumbnail) -> None:
        found.append(match)
        show_head(True)
        with grid:
            with st.container(border=True, key=f"card_match_live_{len(found)}"):
                st.image(match.content, width="stretch")
                st.caption(f"{label} · {match.filename}")

    show_head(True)
    try:
        result = _search(image_bytes, folder_id, progress, on_match)
    except CredentialsMissingError as error:
        _fail(head, progress, str(error))
    except NoFaceError as error:
        _fail(head, progress, str(error))
    except ImageDecodeError:
        _fail(head, progress, "기준 사진을 열 수 없습니다. jpeg, png, webp로 다시 업로드해 주세요.")
    except Exception as error:
        logger.exception("검색에 실패했습니다.")
        _fail(head, progress, f"검색에 실패했습니다: {error}")
    else:
        st.session_state[_RESULT_KEY] = result
        st.session_state[_META_KEY] = {"project_id": project.project_id, "label": label}
        st.rerun()


def _fail(head, progress, message: str) -> None:
    head.empty()
    progress.empty()
    st.error(message)


def _search(image_bytes: bytes, folder_id_value: str, progress, on_match) -> ScanResult:
    _PREP_END = 0.15
    _STAGE_VIEWS = {
        "detector": (0.0, "얼굴 검출 모델 준비 중"),
        "recognizer": (0.04, "얼굴 인식 모델 준비 중"),
    }

    def on_stage(stage: str) -> None:
        if stage in _STAGE_VIEWS:
            ratio, text = _STAGE_VIEWS[stage]
            progress.progress(ratio, text=text)

    try:
        prepare_models(on_stage)
    except Exception as error:
        logger.exception("모델 준비 실패")
        raise RuntimeError(f"얼굴 인식 모델을 준비하지 못했습니다: {error}")

    progress.progress(0.08, text="기준 얼굴 읽는 중")
    ensure_credentials_file()

    try:
        reference = extract_reference(image_bytes)
    except (NoFaceError, ImageDecodeError):
        raise
    except Exception as error:
        logger.exception("기준 얼굴 추출 실패")
        raise RuntimeError(f"기준 얼굴을 추출하지 못했습니다: {error}")

    progress.progress(0.12, text="드라이브 연결 중")
    service, credentials = _drive_client()

    def on_progress(done: int, total: int) -> None:
        if total == 0:
            ratio = 1.0
        else:
            ratio = _PREP_END + (1.0 - _PREP_END) * (done / total)
        progress.progress(min(ratio, 1.0), text=f"사진 확인 중 {done:,}/{total:,}")

    try:
        return scan_folder(
            service, credentials, folder_id_value, reference, on_progress, on_match=on_match
        )
    except Exception as error:
        logger.exception("폴더 스캔 실패")
        raise RuntimeError(f"폴더를 스캔하지 못했습니다: {error}")


def _drive_client():
    credentials = st.session_state.get("drive_credentials")
    service = st.session_state.get("drive_service")
    if credentials is not None and service is not None and credentials.valid:
        return service, credentials
    if (
        credentials is not None
        and service is not None
        and credentials.expired
        and credentials.refresh_token
    ):
        try:
            refresh_access_token(credentials)
        except RefreshError:
            logger.info("저장된 로그인이 취소되어 다시 인증합니다.")
        else:
            return service, credentials
    credentials = load_credentials()
    service = build_drive_service(credentials)
    st.session_state.drive_credentials = credentials
    st.session_state.drive_service = service
    return service, credentials


def _render_result(project: Project, label: str, result: ScanResult) -> None:
    st.markdown(
        '<div class="ctx-result-head">'
        f'<span class="ctx-result-title">{escape(label)}</span>'
        f'<span class="ctx-badge">{result.matched_count:,}</span></div>',
        unsafe_allow_html=True,
    )
    if result.used_largest_of_many:
        st.warning("여러 얼굴이 있어 가장 큰 얼굴을 사용했습니다.")
    st.caption(
        f"매칭 {result.matched_count:,}건 · 불일치 {result.mismatched_count:,}건 · "
        f"얼굴 미검출 {result.undetected_count:,}건 · 스킵 {result.skipped_count:,}건 · "
        f"오류 {result.error_count:,}건"
    )
    if result.total_count == 0:
        st.info("폴더에서 이미지 파일을 찾지 못했습니다.")
        return
    if not result.matches:
        st.info("매칭된 사진이 없습니다. 기준 사진을 바꾸거나 다른 폴더로 다시 찾아 보세요.")
        return
    st.button(
        "인물별 폴더로 저장",
        key="save_person_folder",
        type="primary",
        disabled=True,
        help="다음 업데이트에서 제공됩니다.",
    )
    st.markdown(
        '<div class="ctx-note">폴더 저장은 다음 업데이트에서 제공됩니다. 지금은 드라이브를 읽기 전용으로만 '
        f"연결해서 폴더를 만들거나 사진을 복사할 수 없어요. 저장될 위치(예정): {escape(project.name)} / {escape(label)}</div>",
        unsafe_allow_html=True,
    )
    with st.container(key="result_grid"):
        for index, match in enumerate(result.matches):
            with st.container(border=True, key=f"card_match_{index}"):
                st.image(match.content, width="stretch")
                st.caption(f"{label} · {match.filename}")


def _current_project() -> Project | None:
    project_id = st.session_state.get("active_project_id")
    if not isinstance(project_id, str):
        return None
    return find_project(project_id)


def _render_google_status() -> None:
    """Google credentials 상태를 표시한다."""
    if CREDENTIALS_PATH.is_file():
        st.success("✓ Google Drive 연결됨")
    else:
        st.warning(
            "⚠ Google Drive 미연결: credentials.json이 프로젝트 루트에 없습니다. "
            "Google Cloud에서 Drive API를 활성화하고, OAuth 클라이언트를 데스크톱 앱으로 만든 뒤 "
            "받은 JSON을 루트의 credentials.json으로 저장해 주세요."
        )


def _go_home() -> None:
    target = home_page()
    if target is None:
        st.error("이동할 화면을 찾지 못했습니다.")
        return
    st.switch_page(target)
