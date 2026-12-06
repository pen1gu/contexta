"""기준 사진으로 드라이브 폴더를 검색한다."""

from __future__ import annotations

import logging
import os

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
from contexta.drive import parse_folder_id
from contexta.face import ImageDecodeError, NoFaceError, extract_reference, prepare_models
from contexta.scan import ScanResult, scan_folder

from ui.mock_data import find_sport
from ui.projects import Project, find_project
from ui.routing import home_page

logger = logging.getLogger(__name__)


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
    
    st.caption("내 드라이브 폴더의 직계 사진을 썸네일로 비교합니다. 하위 폴더와 원본 파일은 보지 않습니다.")

    uploaded = st.file_uploader(
        "기준 사진",
        type=["jpg", "jpeg", "png", "webp"],
        help="얼굴이 잘 보이는 사진을 업로드하세요 (최대 200MB)"
    )
    folder_input = st.text_input(
        "폴더 ID 또는 URL",
        value=os.environ.get("DRIVE_FOLDER_ID", ""),
        placeholder="1a2b3c4d5e6f 또는 https://drive.google.com/drive/folders/...",
        key="folder_id_photo_share",
        help="구글 드라이브 폴더 ID 또는 전체 URL을 입력하세요"
    )

    if st.button("검색 시작", type="primary"):
        if uploaded is None:
            st.error("기준 사진을 업로드해 주세요.")
        elif not folder_input.strip():
            st.error("폴더 ID 또는 URL을 입력해 주세요.")
        else:
            folder_id = parse_folder_id(folder_input)
            if not folder_id:
                st.error("올바른 폴더 ID 또는 URL을 입력해 주세요.")
            else:
                try:
                    result = _search(uploaded.getvalue(), folder_id)
                    st.session_state.search_result = result
                except CredentialsMissingError as error:
                    st.error(str(error))
                    st.session_state.pop("search_result", None)
                except NoFaceError as error:
                    st.error(str(error))
                    st.session_state.pop("search_result", None)
                except ImageDecodeError:
                    st.error("기준 사진을 열 수 없습니다. jpeg, png, webp로 다시 업로드해 주세요.")
                    st.session_state.pop("search_result", None)
                except MemoryError:
                    st.error(
                        "메모리가 부족하여 검색할 수 없습니다. "
                        "서버 메모리가 제한되어 있습니다. 로컬 환경에서 실행해 주세요."
                    )
                    st.session_state.pop("search_result", None)
                    logger.exception("메모리 부족으로 검색 실패")
                except Exception as error:
                    logger.exception("검색에 실패했습니다.")
                    st.error(f"검색에 실패했습니다: {error}")
                    st.session_state.pop("search_result", None)

    if "search_result" in st.session_state:
        _render_result(st.session_state.search_result)


def _search(image_bytes: bytes, folder_id_value: str) -> ScanResult:
    progress = st.progress(0.0, text="모델 준비 중")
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
    except MemoryError:
        raise
    except Exception as error:
        logger.exception("모델 준비 실패")
        raise RuntimeError(f"얼굴 인식 모델을 준비하지 못했습니다: {error}")
    
    progress.progress(0.08, text="기준 얼굴 읽는 중")
    ensure_credentials_file()
    
    try:
        reference = extract_reference(image_bytes)
    except (NoFaceError, ImageDecodeError):
        raise
    except MemoryError:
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
        progress.progress(min(ratio, 1.0), text=f"{done:,}/{total:,}")

    try:
        return scan_folder(service, credentials, folder_id_value, reference, on_progress)
    except MemoryError:
        raise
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


def _render_result(result: ScanResult) -> None:
    if result.used_largest_of_many:
        st.warning("여러 얼굴이 있어 가장 큰 얼굴을 사용했습니다.")
    st.write(
        f"매칭 {result.matched_count:,}건 · "
        f"불일치 {result.mismatched_count:,}건 · "
        f"얼굴 미검출 {result.undetected_count:,}건 · "
        f"스킵 {result.skipped_count:,}건 · "
        f"오류 {result.error_count:,}건"
    )
    if result.total_count == 0:
        st.info("폴더에서 이미지 파일을 찾지 못했습니다.")
        return
    if not result.matches:
        st.info("매칭된 사진이 없습니다.")
        return
    columns = st.columns(4)
    for index, match in enumerate(result.matches):
        with columns[index % 4]:
            st.image(match.content, caption=match.filename, width="stretch")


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
