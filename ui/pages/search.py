"""사진 검색: 선수를 고르고 기준 사진으로 드라이브 폴더에서 찾는다."""

from __future__ import annotations

import logging
import os
from html import escape
from io import BytesIO

import streamlit as st
from google.auth.exceptions import RefreshError

from contexta.auth import (
    CredentialsMissingError,
    DriveConnectionStatus,
    DriveLoginRequiredError,
    InsufficientScopeError,
    build_drive_service,
    ensure_credentials_file,
    inspect_drive_connection,
    load_saved_credentials,
    refresh_access_token,
    _check_scopes,
)
from contexta.drive import find_or_create_folder, create_shortcuts_to_folder
from contexta.face import ImageDecodeError, NoFaceError, extract_reference, prepare_models
from contexta.scan import MatchThumbnail, ScanResult, scan_folder

from ui.mock_data import find_sport
from ui.naver_album import Album, AlbumPhoto, album_id_from_url, find_photos_by_player_name, load_album
from ui.naver_photo_import import IMPORT_FOLDER_NAME, ImportResult, import_album_photos
from ui.projects import Project, find_project, update_source_folder
from ui.routing import home_page
from ui.search_model import MANUAL_CHOICE, player_choices, result_label, search_error
from ui.wizard import folder_id_from_input

logger = logging.getLogger(__name__)

_RESULT_KEY = "search_result"
_META_KEY = "search_result_meta"
_ALBUM_KEY = "search_naver_album"
_SELECTED_PHOTOS_KEY = "search_selected_photos"
_ALBUM_SAVE_KEY = "search_album_drive_save"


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
    label, uploaded, folder_input, save_folder, include_subfolders = _render_form(project)
    error = search_error(label, uploaded is not None, folder_input)
    if st.button("검색 시작", key="search_start", type="primary", disabled=bool(error)):
        if uploaded is not None:
            _run_search(project, label, uploaded, folder_input, save_folder, include_subfolders)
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


def _render_form(project: Project) -> tuple[str, object, str, bool, bool]:
    with st.container(border=True, key="card_search_form"):
        player_column, photo_column, folder_column = st.columns(3, gap="large")
        with player_column:
            label = _render_player_picker(project)
        with photo_column:
            st.markdown(_field_title(2, "기준 사진"), unsafe_allow_html=True)
            uploaded = _render_reference_photo_picker(project, label)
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
            include_subfolders = st.checkbox(
                "하위 폴더 포함 (네이버 스포츠 사진 등)",
                value=True,
                key=f"search_subfolders_{project.project_id}",
            )
    return label, uploaded, folder_input, save_folder, include_subfolders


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


def _render_reference_photo_picker(project: Project, player_name: str) -> object:
    """기준 사진 선택: 직접 업로드 또는 네이버 앨범에서 선택"""
    _render_naver_album_input(project)
    
    album = st.session_state.get(_ALBUM_KEY)
    if isinstance(album, Album) and player_name.strip():
        return _render_album_photo_selector(album, player_name, project)
    
    uploaded = st.file_uploader(
        "기준 사진",
        type=["jpg", "jpeg", "png", "webp"],
        help="얼굴이 잘 보이는 사진을 업로드하세요 (최대 200MB)",
        label_visibility="collapsed",
        key=f"ref_upload_{project.project_id}",
    )
    if uploaded is not None:
        st.image(uploaded, width=120)
    return uploaded


def _render_naver_album_input(project: Project) -> None:
    """네이버 앨범 URL 입력란"""
    st.caption("네이버 포토 앨범에서 기준 사진 선택 (선택사항)")
    album_url = st.text_input(
        "네이버 앨범 URL",
        value="",
        placeholder="https://m.sports.naver.com/kfootball/photo/viewer?albumId=...",
        key=f"naver_album_url_{project.project_id}",
        label_visibility="collapsed",
    )
    
    if album_url.strip():
        if st.button("앨범 불러오기", key=f"load_album_{project.project_id}", type="secondary"):
            try:
                album = load_album(album_url)
                st.session_state[_ALBUM_KEY] = album
                st.session_state[_SELECTED_PHOTOS_KEY] = []
                _save_album_to_drive(project, album)
                st.success(f"{len(album.photos)}장의 사진을 불러왔습니다.", icon=":material/check_circle:")
                st.rerun()
            except Exception as error:
                st.error(f"앨범을 불러오지 못했습니다: {error}")
    
    album = st.session_state.get(_ALBUM_KEY)
    if isinstance(album, Album):
        st.info(f"앨범 불러옴: {album.title or album.album_id} ({len(album.photos)}장)", icon=":material/photo_library:")
        _render_album_save_notice(project, album)
        if st.button("앨범 지우기", key=f"clear_album_{project.project_id}", type="secondary"):
            st.session_state.pop(_ALBUM_KEY, None)
            st.session_state.pop(_SELECTED_PHOTOS_KEY, None)
            st.session_state.pop(_ALBUM_SAVE_KEY, None)
            st.rerun()


def _save_album_to_drive(project: Project, album: Album) -> None:
    """불러온 앨범 사진을 프로젝트 사진 폴더의 '네이버 스포츠 사진'에 올린다. 이미 있는 사진은 건너뛴다."""
    key = (project.project_id, album.album_id)
    if not project.source_folder_id:
        st.session_state[_ALBUM_SAVE_KEY] = (
            key,
            "info",
            "프로젝트에 사진 폴더가 없어 드라이브에 저장하지 않았습니다.",
            "",
        )
        return
    try:
        service, _ = _drive_client()
        bar = st.progress(0.0, text=f'"{IMPORT_FOLDER_NAME}" 폴더에 저장 중')

        def on_progress(done: int, total: int) -> None:
            bar.progress(min(1.0, done / total) if total else 1.0, text=f"드라이브에 저장 중 {done}/{total}")

        result = import_album_photos(service, project.source_folder_id, album, progress=on_progress)
    except (DriveLoginRequiredError, InsufficientScopeError, CredentialsMissingError) as error:
        st.session_state[_ALBUM_SAVE_KEY] = (key, "warning", f"드라이브에 저장하지 않았습니다. {error}", "")
        return
    except Exception as error:
        logger.exception("앨범 사진을 드라이브에 저장하지 못했습니다.")
        st.session_state[_ALBUM_SAVE_KEY] = (key, "warning", f"드라이브에 저장하지 못했습니다: {error}", "")
        return
    bar.empty()
    st.session_state[_ALBUM_SAVE_KEY] = (key, "success", _album_save_text(result), result.folder_id)


def _album_save_text(result: ImportResult) -> str:
    text = f'"{IMPORT_FOLDER_NAME}" 폴더에 {result.uploaded}장 저장했습니다.'
    if result.skipped:
        text += f" 이미 있던 {result.skipped}장은 건너뛰었습니다."
    if result.failed:
        text += f" {len(result.failed)}장은 저장하지 못했습니다. '드라이브에 다시 저장'을 눌러 다시 시도해 주세요."
    return text


def _render_album_save_notice(project: Project, album: Album) -> None:
    saved = st.session_state.get(_ALBUM_SAVE_KEY)
    if isinstance(saved, tuple) and len(saved) == 4 and saved[0] == (project.project_id, album.album_id):
        _, kind, message, folder_id = saved
        {"success": st.success, "warning": st.warning}.get(kind, st.info)(message)
        if folder_id:
            st.markdown(
                '<span class="ctx-link">'
                f'<a href="https://drive.google.com/drive/folders/{escape(folder_id, quote=True)}" target="_blank" '
                f'rel="noopener noreferrer">드라이브의 "{IMPORT_FOLDER_NAME}" 폴더 열기</a></span>',
                unsafe_allow_html=True,
            )
    if project.source_folder_id and st.button(
        "드라이브에 다시 저장", key=f"album_resave_{project.project_id}", type="tertiary"
    ):
        _save_album_to_drive(project, album)
        st.rerun()


def _render_album_photo_selector(album: Album, player_name: str, project: Project) -> object:
    """앨범에서 선수 이름과 매칭되는 사진들을 보여주고 선택할 수 있게 함"""
    matched_photos = find_photos_by_player_name(album.photos, player_name)
    
    if not matched_photos:
        st.warning(f"'{player_name}' 이름이 캡션에 포함된 사진이 없습니다. 사진을 직접 업로드하세요.")
        uploaded = st.file_uploader(
            "기준 사진",
            type=["jpg", "jpeg", "png", "webp"],
            help="얼굴이 잘 보이는 사진을 업로드하세요 (최대 200MB)",
            label_visibility="collapsed",
            key=f"ref_upload_fallback_{project.project_id}",
        )
        if uploaded is not None:
            st.image(uploaded, width=120)
        return uploaded
    
    st.success(f"'{player_name}' 이름이 캡션에 포함된 사진 {len(matched_photos)}장 발견", icon=":material/check_circle:")
    
    selected_photo_ids = st.session_state.get(_SELECTED_PHOTOS_KEY, [])
    if not selected_photo_ids:
        selected_photo_ids = [photo.photo_id for photo in matched_photos]
        st.session_state[_SELECTED_PHOTOS_KEY] = selected_photo_ids
    
    with st.expander(f"기준 사진 선택 ({len(selected_photo_ids)}/{len(matched_photos)}장 선택됨)", expanded=True):
        st.caption("선택된 사진들을 순서대로 시도하여 얼굴이 검출되는 첫 번째 사진을 기준으로 사용합니다.")
        
        col1, col2 = st.columns([1, 1])
        with col1:
            if st.button("전체 선택", key=f"select_all_{project.project_id}", type="secondary"):
                st.session_state[_SELECTED_PHOTOS_KEY] = [photo.photo_id for photo in matched_photos]
                st.rerun()
        with col2:
            if st.button("전체 해제", key=f"deselect_all_{project.project_id}", type="secondary"):
                st.session_state[_SELECTED_PHOTOS_KEY] = []
                st.rerun()
        
        for photo in matched_photos:
            is_selected = photo.photo_id in selected_photo_ids
            title = photo.title if len(photo.title) <= 80 else f"{photo.title[:77]}..."
            if st.checkbox(
                title,
                value=is_selected,
                key=f"photo_select_{photo.photo_id}",
            ):
                if photo.photo_id not in selected_photo_ids:
                    selected_photo_ids.append(photo.photo_id)
            else:
                if photo.photo_id in selected_photo_ids:
                    selected_photo_ids.remove(photo.photo_id)
    
    st.session_state[_SELECTED_PHOTOS_KEY] = selected_photo_ids
    
    if selected_photo_ids:
        return _create_album_reference_object(matched_photos, selected_photo_ids)
    else:
        st.warning("기준 사진을 하나 이상 선택하세요.")
        return None


def _create_album_reference_object(photos: tuple[AlbumPhoto, ...], selected_ids: list[str]) -> object:
    """선택된 앨범 사진들을 file-like 객체로 반환 (첫 번째 사진만)"""
    selected_photos = [photo for photo in photos if photo.photo_id in selected_ids]
    if not selected_photos:
        return None
    
    return _AlbumReferenceWrapper(selected_photos)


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
    project: Project,
    label: str,
    reference_obj: object,
    folder_input: str,
    save_folder: bool,
    include_subfolders: bool = True,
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
                _render_drive_link(match)

    show_head(True)
    try:
        if isinstance(reference_obj, _AlbumReferenceWrapper):
            image_bytes = reference_obj.getvalue()
        else:
            image_bytes = reference_obj.getvalue()
        result = _search(image_bytes, folder_id, progress, on_match, include_subfolders)
    except CredentialsMissingError as error:
        _fail(head, progress, str(error))
    except (DriveLoginRequiredError, InsufficientScopeError) as error:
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
        st.session_state[_META_KEY] = {
            "project_id": project.project_id,
            "label": label,
            "folder_id": folder_id,
        }
        st.rerun()


def _fail(head, progress, message: str) -> None:
    head.empty()
    progress.empty()
    st.error(message)


def _search(
    image_bytes: bytes, folder_id_value: str, progress, on_match, include_subfolders: bool = True
) -> ScanResult:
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
            service,
            credentials,
            folder_id_value,
            reference,
            on_progress,
            on_match=on_match,
            include_subfolders=include_subfolders,
        )
    except Exception as error:
        logger.exception("폴더 스캔 실패")
        raise RuntimeError(f"폴더를 스캔하지 못했습니다: {error}")


def _drive_client():
    """저장된 로그인만 사용한다. 브라우저 로그인은 오른쪽 위 연결 버튼에서만 시작한다."""
    credentials = st.session_state.get("drive_credentials")
    service = st.session_state.get("drive_service")
    if credentials is not None and service is not None and credentials.valid:
        _check_scopes(credentials)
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
            _check_scopes(credentials)
            return service, credentials
    credentials = load_saved_credentials()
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
    
    folder_id_value = st.session_state.get(_META_KEY, {}).get("folder_id", "")
    
    if st.button(
        "인물별 폴더로 저장",
        key="save_person_folder",
        type="primary",
    ):
        _save_to_person_folder(project, label, result, folder_id_value)
    
    with st.container(key="result_grid"):
        for index, match in enumerate(result.matches):
            with st.container(border=True, key=f"card_match_{index}"):
                st.image(match.content, width="stretch")
                st.caption(f"{label} · {match.filename}")
                _render_drive_link(match)


def _render_drive_link(match: MatchThumbnail) -> None:
    if not match.drive_link:
        return
    st.markdown(
        '<span class="ctx-link">'
        f'<a href="{escape(match.drive_link, quote=True)}" target="_blank" '
        'rel="noopener noreferrer">드라이브에서 열기</a></span>',
        unsafe_allow_html=True,
    )


def _current_project() -> Project | None:
    project_id = st.session_state.get("active_project_id")
    if not isinstance(project_id, str):
        return None
    return find_project(project_id)


def _render_google_status() -> None:
    """구글 드라이브 연결 상태를 표시한다. 연결은 오른쪽 위 버튼에서 한다."""
    connection = inspect_drive_connection()
    if not connection.credentials_file_exists:
        st.warning(
            icon=":material/warning:",
            body="credentials.json이 프로젝트 루트에 없습니다. "
            "Google Cloud에서 Drive API를 활성화하고, OAuth 클라이언트를 데스크톱 앱으로 만든 뒤 "
            "받은 JSON을 루트의 credentials.json으로 저장해 주세요."
        )
    elif connection.status is DriveConnectionStatus.CONNECTED:
        st.caption(":material/check_circle: 구글 드라이브 연결됨")
    elif connection.status is DriveConnectionStatus.RECONNECT_NEEDED:
        st.warning(
            icon=":material/warning:",
            body="구글 드라이브 다시 연결 필요: 저장된 로그인에 드라이브 전체 권한이 없습니다. "
            "화면 오른쪽 위의 '드라이브 다시 연결 필요'에서 다시 연결해 주세요."
        )
    else:
        st.info("구글 드라이브가 연결되지 않았습니다. 화면 오른쪽 위의 '구글 드라이브 연결' 버튼으로 연결해 주세요.")


def _save_to_person_folder(project: Project, label: str, result: ScanResult, source_folder_id: str) -> None:
    """매칭된 사진들을 선수 이름의 폴더로 복사한다."""
    if not result.matches:
        st.warning("저장할 사진이 없습니다.")
        return
    
    if not source_folder_id:
        st.error("원본 폴더 ID를 찾을 수 없습니다.")
        return
    
    progress = st.progress(0.0, text="드라이브 연결 중...")
    
    try:
        service, credentials = _drive_client()
    except (InsufficientScopeError, DriveLoginRequiredError) as error:
        st.error(str(error))
        return
    except Exception as error:
        logger.exception("드라이브 연결 실패")
        st.error(f"드라이브에 연결하지 못했습니다: {error}")
        return
    
    progress.progress(0.2, text="폴더 준비 중...")
    
    try:
        # 프로젝트 이름의 폴더를 찾거나 만든다
        project_folder_id = find_or_create_folder(service, source_folder_id, project.name)
        
        # 선수 이름의 폴더를 만든다
        person_folder_id = find_or_create_folder(service, project_folder_id, label)
        
        progress.progress(0.4, text="파일 복사 중...")
        
        # 검색 결과에 담긴 드라이브 파일 ID를 쓴다. 하위 폴더의 사진도 찾을 수 있다.
        file_ids_to_copy = list(dict.fromkeys(match.file_id for match in result.matches if match.file_id))

        if not file_ids_to_copy:
            st.warning("복사할 파일을 찾지 못했습니다.")
            return
        
        progress.progress(0.6, text=f"{len(file_ids_to_copy)}개 바로가기 생성 중...")
        
        created_count, skipped_count = create_shortcuts_to_folder(service, file_ids_to_copy, person_folder_id)
        
        progress.progress(1.0, text="완료!")
        progress.empty()
        
        # 폴더 링크 생성
        folder_url = f"https://drive.google.com/drive/folders/{person_folder_id}"
        
        st.success(
            f"저장 완료: {created_count}개 바로가기 생성됨"
            + (f", {skipped_count}개 이미 존재" if skipped_count > 0 else ""),
            icon=":material/check_circle:",
        )
        st.markdown(
            f'<div class="ctx-link">드라이브 폴더 열기: <a href="{folder_url}" target="_blank" rel="noopener noreferrer">{escape(project.name)} / {escape(label)}</a></div>',
            unsafe_allow_html=True,
        )
        
    except Exception as error:
        logger.exception("폴더 저장 실패")
        progress.empty()
        st.error(f"폴더에 저장하지 못했습니다: {error}")


def _go_home() -> None:
    target = home_page()
    if target is None:
        st.error("이동할 화면을 찾지 못했습니다.")
        return
    st.switch_page(target)


class _AlbumReferenceWrapper:
    """네이버 앨범 사진들을 file-like 객체처럼 사용할 수 있게 해주는 래퍼
    
    여러 사진 중 얼굴이 검출되는 첫 번째 사진을 사용합니다.
    """
    
    def __init__(self, photos: list[AlbumPhoto]):
        self.photos = photos
    
    def getvalue(self) -> bytes:
        """사진들을 순서대로 다운로드하여 첫 번째 유효한 사진을 반환
        
        얼굴이 검출되지 않는 사진은 건너뛰고 다음 사진을 시도합니다.
        """
        if not self.photos:
            raise ValueError("선택된 사진이 없습니다.")
        
        import urllib.request
        
        tried_count = 0
        for photo in self.photos:
            tried_count += 1
            try:
                request = urllib.request.Request(
                    photo.image_url,
                    headers={
                        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                        "Referer": "https://m.sports.naver.com/",
                    }
                )
                with urllib.request.urlopen(request, timeout=20) as response:
                    image_bytes = response.read()
                
                # 얼굴 검출 테스트
                try:
                    from contexta.face import extract_embeddings
                    embeddings = extract_embeddings(image_bytes)
                    if embeddings:
                        logger.info(f"앨범 사진 {tried_count}/{len(self.photos)}에서 얼굴 {len(embeddings)}개 검출")
                        return image_bytes
                    else:
                        logger.info(f"앨범 사진 {tried_count}/{len(self.photos)}: 얼굴 미검출, 다음 사진 시도")
                except Exception as face_error:
                    logger.warning(f"앨범 사진 {tried_count}/{len(self.photos)}: 얼굴 검출 실패", exc_info=face_error)
                
            except Exception as error:
                logger.warning(f"사진 다운로드 실패: {photo.photo_id}", exc_info=error)
                continue
        
        raise NoFaceError()
