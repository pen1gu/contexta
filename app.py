"""구글 드라이브 폴더 얼굴 검색. 검색 버튼을 누를 때만 인증한다."""

from __future__ import annotations

import logging
import os
from pathlib import Path

import streamlit as st
from google.auth.exceptions import RefreshError

from contexta.auth import (
    CredentialsMissingError,
    build_drive_service,
    ensure_credentials_file,
    load_credentials,
    refresh_access_token,
)
from contexta.face import ImageDecodeError, NoFaceError, extract_reference, prepare_models
from contexta.scan import ScanResult, scan_folder

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
logger = logging.getLogger(__name__)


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


st.set_page_config(page_title="Contexta", layout="wide")

_PREP_END = 0.15
_STAGE_VIEWS = {
    "detector": (0.0, "얼굴 검출 모델을 준비하는 중"),
    "recognizer": (0.04, "얼굴 인식 모델을 준비하는 중"),
    "reference": (0.08, "기준 얼굴을 읽는 중"),
    "drive": (0.12, "드라이브에 연결하는 중"),
    "listing": (_PREP_END, "폴더 목록을 가져오는 중"),
}


def _show_stage(progress, stage: str) -> None:
    ratio, text = _STAGE_VIEWS[stage]
    progress.progress(ratio, text=text)


def _fail_search(status, message: str) -> None:
    if status is not None:
        status.update(label="검색에 실패했습니다", state="error")
    st.error(message)


def _search(image_bytes: bytes, folder_id_value: str, progress) -> ScanResult:
    prepare_models(lambda stage: _show_stage(progress, stage))

    _show_stage(progress, "reference")
    reference = extract_reference(image_bytes)

    _show_stage(progress, "drive")
    ensure_credentials_file()
    service, credentials = _drive_client()

    def on_before_list() -> None:
        _show_stage(progress, "listing")

    def on_progress(done: int, total: int) -> None:
        if total == 0:
            ratio = 1.0
        else:
            ratio = _PREP_END + (1.0 - _PREP_END) * (done / total)
        progress.progress(min(ratio, 1.0), text=f"사진 처리 {done}/{total}")

    return scan_folder(
        service,
        credentials,
        folder_id_value,
        reference,
        on_progress,
        on_before_list,
    )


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


st.title("Contexta")

uploaded = st.file_uploader("기준 사진", type=["jpg", "jpeg", "png", "webp"])
folder_id = st.text_input(
    "폴더 ID",
    value=os.environ.get("DRIVE_FOLDER_ID", ""),
    placeholder="드라이브 폴더 ID",
    key="folder_id_photo_share",
)

if st.button("검색 시작", type="primary"):
    if uploaded is None:
        st.error("기준 사진을 업로드해 주세요.")
    elif not folder_id.strip():
        st.error("폴더 ID를 입력해 주세요.")
    else:
        status = None
        try:
            with st.status("검색 중", expanded=True) as status:
                progress = st.progress(0.0, text="얼굴 검출 모델을 준비하는 중")
                result = _search(uploaded.getvalue(), folder_id.strip(), progress)
                status.update(label="검색을 마쳤습니다", state="complete")
            _render_result(result)
        except CredentialsMissingError as error:
            _fail_search(status, str(error))
        except NoFaceError as error:
            _fail_search(status, str(error))
        except ImageDecodeError:
            _fail_search(
                status,
                "기준 사진을 열 수 없습니다. jpeg, png, webp로 다시 업로드해 주세요.",
            )
        except Exception as error:
            logger.exception("검색에 실패했습니다.")
            _fail_search(status, f"검색에 실패했습니다: {error}")
