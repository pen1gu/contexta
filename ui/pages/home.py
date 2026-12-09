"""프로젝트를 고르거나 만들고 사진 분류와 사진 검색으로 들어간다."""

from __future__ import annotations

import logging
from datetime import date
from html import escape

import streamlit as st

from contexta.auth import (
    CredentialsMissingError,
    DriveConnectionStatus,
    DriveLoginRequiredError,
    InsufficientScopeError,
    build_drive_service,
    inspect_drive_connection,
    load_saved_credentials,
)
from ui.mock_data import find_sport
from ui.naver_photo_import import IMPORT_FOLDER_NAME, ImportResult, import_album_photos, load_game_album
from ui.naver_sports import LoadedGame, load_game, roster_people
from ui.projects import (
    Project,
    connect_naver_game,
    create_project,
    delete_project,
    disconnect_naver_game,
    find_project,
    load_projects,
    save_imported_game,
    touch_project,
)
from ui.sport_cards import render_sport_picker
from ui.time_labels import date_label, parse_timestamp, relative_label
from ui.wizard import (
    STEP_LABELS,
    Draft,
    NAVER_URL_EXAMPLE,
    folder_id_from_input,
    step_error,
)


logger = logging.getLogger(__name__)

_targets: dict[str, object] = {}
_WORDMARK = '<div class="ctx-wordmark"><span class="ctx-mark"></span>Contexta</div>'
_NO_EVENT = "경기 정보 없음"
_NAVER_FORM_KEY = "hub_naver_form"
_NAVER_ERROR_KEY = "hub_naver_error"
_NAVER_INPUT_KEY = "hub_naver_input"
_PHOTO_RESULT_KEY = "hub_naver_photo_result"
_DRIVE_CONNECT_HINT = "구글 드라이브가 연결되어 있지 않습니다. 오른쪽 위 '구글 드라이브 연결' 버튼으로 먼저 연결해 주세요."


def bind_targets(targets: dict[str, object]) -> None:
    """사진 분류와 사진 검색으로 이동할 페이지 객체를 연결한다."""
    _targets.clear()
    _targets.update(targets)


def render() -> None:
    if st.session_state.get("creating_project") is True:
        _render_create()
        return
    _clear_draft()
    project_id = st.session_state.get("active_project_id")
    project = find_project(project_id if isinstance(project_id, str) else None)
    if isinstance(project_id, str) and project is None:
        st.session_state.pop("active_project_id", None)
        st.rerun()
        return
    if project is None:
        _render_list()
        return
    _render_hub(project)


def _clear_draft() -> None:
    for key in list(st.session_state.keys()):
        if key in ("draft", "draft_game", "wizard_step", "creating_project", "sport_search_query") or str(key).startswith("w_"):
            st.session_state.pop(key, None)


def _start_create() -> None:
    _clear_draft()
    st.session_state.creating_project = True
    st.session_state.wizard_step = 0
    st.rerun()


def _draft() -> Draft:
    draft = st.session_state.get("draft")
    if not isinstance(draft, Draft):
        draft = Draft()
        st.session_state.draft = draft
    return draft


def _render_create() -> None:
    draft = _draft()
    step = st.session_state.get("wizard_step")
    step = step if isinstance(step, int) and 0 <= step < len(STEP_LABELS) else 0
    st.title("새 프로젝트")
    st.markdown(_stepper_html(step), unsafe_allow_html=True)
    existing_names = tuple(project.name for project in load_projects())
    with st.container(border=True, key="card_wizard"):
        if step == 0:
            _step_name(draft)
        elif step == 1:
            render_sport_picker(draft)
        else:
            _step_event(draft)
    error = step_error(draft, step, existing_names)
    if error and (step != 0 or draft.name.strip()):
        st.caption(f":red[{error}]")
    elif error:
        st.caption(error)
    with st.container(horizontal=True):
        if step > 0 and st.button("이전", key="wizard_prev", type="secondary"):
            st.session_state.wizard_step = step - 1
            st.rerun()
        if step < len(STEP_LABELS) - 1:
            if st.button("다음", key="wizard_next", type="primary", disabled=bool(error)):
                st.session_state.wizard_step = step + 1
                st.rerun()
        elif st.button("만들기", key="create_project", type="primary", disabled=bool(error)):
            _commit_create(draft)
        if st.button("취소", key="cancel_create", type="tertiary"):
            _clear_draft()
            st.rerun()


def _stepper_html(step: int) -> str:
    parts: list[str] = []
    for index, label in enumerate(STEP_LABELS):
        state = "is-active" if index == step else "is-done" if index < step else ""
        mark = "✓" if index < step else str(index + 1)
        parts.append(
            f'<span class="ctx-step {state}"><span class="ctx-step-n">{mark}</span>{label}</span>'
        )
        if index < len(STEP_LABELS) - 1:
            parts.append('<span class="ctx-step-line"></span>')
    return f'<div class="ctx-steps">{"".join(parts)}</div>'


def _step_name(draft: Draft) -> None:
    st.markdown('<div class="ctx-help">경기나 행사를 구분할 이름을 정해 주세요.</div>', unsafe_allow_html=True)
    draft.name = st.text_input(
        "프로젝트 이름",
        value=draft.name,
        key="w_name",
        max_chars=60,
        placeholder="예: K리그1 38R 제주 vs 부천 (최대 60자)",
    )


def _step_event(draft: Draft) -> None:
    st.markdown(
        '<div class="ctx-help">네이버 스포츠 경기 링크를 붙이면 제목과 날짜, 선수 명단을 채워 줍니다. '
        "링크가 없으면 직접 입력하거나 비워 두고 건너뛰어도 됩니다.</div>",
        unsafe_allow_html=True,
    )
    link_column, fetch_column = st.columns([5, 1], vertical_alignment="bottom")
    with link_column:
        draft.naver_input = st.text_input(
            "네이버 경기 링크 (선택)",
            value=draft.naver_input,
            key="w_naver_url",
            placeholder=NAVER_URL_EXAMPLE,
        )
    with fetch_column:
        fetch = st.button(
            "불러오기",
            key="naver_fetch",
            type="secondary",
            disabled=not draft.naver_input.strip(),
            use_container_width=True,
        )
    if fetch:
        _load_naver(draft)
    game = st.session_state.get("draft_game")
    if isinstance(game, LoadedGame):
        _render_loaded_game(draft, game)
    title_column, date_column = st.columns([2, 1])
    with title_column:
        draft.event_title = st.text_input(
            "경기 제목 (선택)",
            value=draft.event_title,
            key="w_event_title",
            max_chars=80,
            placeholder="예: 제주 SK FC vs 부천FC1995",
        )
    with date_column:
        picked = st.date_input(
            "경기 날짜 (선택)",
            value=date.fromisoformat(draft.event_date) if draft.event_date else None,
            key="w_event_date",
            format="YYYY-MM-DD",
        )
        draft.event_date = picked.isoformat() if picked is not None else ""
    st.markdown('<div class="ctx-help" style="margin-top:0.5rem">사진이 들어 있는 구글 드라이브 폴더가 있으면 함께 연결해 두세요. 사진 검색의 기본 폴더가 됩니다.</div>', unsafe_allow_html=True)
    draft.folder_input = st.text_input(
        "구글 드라이브 폴더 (선택)",
        value=draft.folder_input,
        key="w_folder",
        placeholder="https://drive.google.com/drive/folders/... 또는 폴더 ID",
    )
    try:
        folder_id = folder_id_from_input(draft.folder_input)
    except ValueError:
        return
    if folder_id:
        st.caption(f"인식한 폴더 ID: {folder_id}")


def _load_naver(draft: Draft) -> None:
    url = draft.naver_input.strip()
    try:
        with st.spinner("경기 정보를 불러오는 중입니다."):
            game = load_game(url)
    except RuntimeError as error:
        st.session_state.pop("draft_game", None)
        draft.naver_url = ""
        st.error(str(error))
        st.caption(
            f"링크는 이런 모양이어야 합니다: {NAVER_URL_EXAMPLE} "
            "링크가 맞는데도 안 되면 아래에 직접 입력하거나 건너뛰어 주세요."
        )
        return
    st.session_state.draft_game = game
    draft.naver_url = url
    if game.event_title:
        draft.event_title = game.event_title
        st.session_state.w_event_title = game.event_title
    if game.event_date:
        draft.event_date = game.event_date
        st.session_state.w_event_date = date.fromisoformat(game.event_date)


def _render_loaded_game(draft: Draft, game: LoadedGame) -> None:
    meta_parts = [part for part in (game.competition, game.venue, date_label(game.event_date) if game.event_date else "") if part]
    counts = f"타임라인 {len(game.timeline)}건 · 선수 {len(roster_people(game))}명"
    meta = " · ".join((*meta_parts, counts))
    title = escape(game.event_title) if game.event_title else "경기 정보를 불러왔습니다"
    st.markdown(
        f'<div class="ctx-loaded"><div class="ctx-loaded-title">{title}</div>'
        f'<div class="ctx-loaded-meta">{escape(meta)}<br>아래 제목과 날짜에 채웠어요. 필요하면 고쳐 주세요.</div></div>',
        unsafe_allow_html=True,
    )
    if st.button("불러온 경기 지우기", key="naver_clear", type="tertiary"):
        st.session_state.pop("draft_game", None)
        draft.naver_url = ""
        st.rerun()


def _commit_create(draft: Draft) -> None:
    game = st.session_state.get("draft_game")
    try:
        project = create_project(
            draft.name,
            draft.sport_id,
            event_title=draft.event_title,
            event_date=draft.event_date,
            source_folder_id=folder_id_from_input(draft.folder_input),
            naver_game_url=draft.naver_url if isinstance(game, LoadedGame) else "",
        )
    except (RuntimeError, ValueError) as error:
        st.error(str(error))
        return
    if isinstance(game, LoadedGame):
        try:
            save_imported_game(
                project.project_id, game.timeline, game.highlight_ids, roster_people(game)
            )
        except RuntimeError as error:
            st.session_state.flash = f"프로젝트는 만들었지만 경기 타임라인과 명단을 저장하지 못했습니다. {error}"
    st.session_state.active_project_id = project.project_id
    _clear_draft()
    st.rerun()


def _render_list() -> None:
    projects = load_projects()
    with st.container(horizontal=True, vertical_alignment="center", key="home_header"):
        st.markdown(_WORDMARK, unsafe_allow_html=True)
        if st.button("새 프로젝트", key="new_project", type="primary"):
            _start_create()
    if not projects:
        _render_empty()
        return
    st.markdown(
        f'<div class="ctx-section">프로젝트 <span>{len(projects)}</span></div>',
        unsafe_allow_html=True,
    )
    ordered = sorted(projects, key=_activity_time, reverse=True)
    with st.container(key="project_grid"):
        for project in ordered:
            _render_project_card(project)


def _activity_time(project: Project) -> float:
    moment = parse_timestamp(project.updated_at) or parse_timestamp(project.created_at)
    return moment.timestamp() if moment is not None else 0.0


def _render_empty() -> None:
    with st.container(key="empty_state"):
        st.markdown(
            '<div class="ctx-empty"><div class="ctx-empty-icon is-folder" role="img" aria-label="프로젝트 없음"></div>'
            '<div class="ctx-empty-title">아직 프로젝트가 없어요</div>'
            '<div class="ctx-empty-text">경기 하나를 프로젝트로 만들면 사진을 상황별로 나누고 '
            "선수별로 찾을 수 있어요.</div></div>",
            unsafe_allow_html=True,
        )
        if st.button("첫 프로젝트 만들기", key="new_project_empty", type="primary"):
            _start_create()


def _render_project_card(project: Project) -> None:
    with st.container(border=True, key=f"card_project_{project.project_id}"):
        st.markdown(_card_html(project), unsafe_allow_html=True)
        if st.button("열기", key=f"project_{project.project_id}", type="tertiary"):
            _open_project(project.project_id)


def _card_html(project: Project) -> str:
    event = escape(project.event_title) if project.event_title else f'<span class="ctx-muted">{_NO_EVENT}</span>'
    return (
        '<div class="ctx-card">'
        f'<span class="ctx-chip">{escape(_sport_name(project.sport_id))}</span>'
        f'<div class="ctx-card-title">{escape(project.name)}</div>'
        f'<div class="ctx-card-event">{event}</div>'
        '<div class="ctx-kvs">'
        f'{_kv("경기일", date_label(project.event_date))}'
        f'{_kv("만든 날짜", date_label(project.created_at))}'
        f'{_kv("마지막 작업", relative_label(project.updated_at or project.created_at))}'
        "</div></div>"
    )


def _kv(label: str, value: str) -> str:
    return f'<div class="ctx-kv"><span>{label}</span><b>{escape(value)}</b></div>'


def _open_project(project_id: str) -> None:
    try:
        touch_project(project_id)
    except RuntimeError as error:
        st.error(str(error))
        return
    st.session_state.active_project_id = project_id
    st.rerun()


def _render_hub(project: Project) -> None:
    if st.button("프로젝트 목록", key="project_list", type="tertiary", icon=":material/arrow_back:"):
        st.session_state.pop("active_project_id", None)
        st.session_state.pop("confirm_delete", None)
        _close_naver_form()
        st.rerun()
    flash = st.session_state.pop("flash", None)
    if isinstance(flash, str):
        st.warning(flash)
    st.title(project.name)
    st.markdown(
        f'<div class="ctx-hub-chips"><span class="ctx-chip">{escape(_sport_name(project.sport_id))}</span>'
        f"<span>{escape(project.event_title) if project.event_title else _NO_EVENT}</span></div>",
        unsafe_allow_html=True,
    )
    with st.container(border=True, key="card_hub_info"):
        _render_info(project)
        _render_naver_form(project)
    _render_photo_import(project)
    st.markdown('<div class="ctx-section">작업</div>', unsafe_allow_html=True)
    with st.container(key="task_grid"):
        _render_task_card(
            "classify",
            "사진 분류",
            "경기 타임라인과 선수 명단에서 하이라이트와 인원을 골라, 사진을 나눌 기준을 만듭니다.",
            "사진 분류 열기",
        )
        _render_task_card(
            "search",
            "사진 검색",
            "기준 사진 한 장으로 드라이브 폴더에서 같은 사람이 나온 사진을 찾습니다.",
            "사진 검색 열기",
        )
    st.divider()
    _render_delete(project)


def _render_info(project: Project) -> None:
    items = (
        ("종목", escape(_sport_name(project.sport_id))),
        ("경기", escape(project.event_title or _NO_EVENT)),
        ("경기일", date_label(project.event_date)),
        ("만든 날짜", date_label(project.created_at)),
        ("마지막 작업", escape(relative_label(project.updated_at or project.created_at))),
        ("사진 폴더", _folder_html(project)),
    )
    with st.container(key="hub_info_grid"):
        columns = st.columns(len(items) + 1)
        for column, (label, value) in zip(columns, items):
            with column:
                st.markdown(_info_item_html(label, value), unsafe_allow_html=True)
        with columns[-1]:
            st.markdown(_info_item_html("네이버 경기", _naver_html(project)), unsafe_allow_html=True)
            _render_naver_actions(project)


def _info_item_html(label: str, value: str) -> str:
    return (
        '<div class="ctx-info-item">'
        f'<span class="ctx-info-label">{label}</span>'
        f'<span class="ctx-info-value">{value}</span></div>'
    )


def _render_naver_actions(project: Project) -> None:
    form_open = st.session_state.get(_NAVER_FORM_KEY) == project.project_id
    with st.container(horizontal=True, key=f"hub_naver_actions_{project.project_id}"):
        if not project.naver_game_url:
            if not form_open and st.button("연결하기", key="hub_naver_connect", type="tertiary"):
                _open_naver_form(project.project_id)
            return
        if not form_open and st.button("변경", key="hub_naver_change", type="tertiary"):
            _open_naver_form(project.project_id)
        if st.button("연결 해제", key="hub_naver_disconnect", type="tertiary"):
            try:
                disconnect_naver_game(project.project_id)
            except RuntimeError as error:
                st.error(str(error))
                return
            _close_naver_form()
            st.session_state.hub_notice = (
                "success",
                "네이버 경기 연결을 해제했습니다. 불러온 타임라인과 명단은 그대로 두었습니다.",
            )
            st.rerun()


def _render_naver_form(project: Project) -> None:
    notice = st.session_state.pop("hub_notice", None)
    if isinstance(notice, tuple) and len(notice) == 2:
        kind, message = notice
        if kind == "success":
            st.success(message)
        else:
            st.error(message)
    if st.session_state.get(_NAVER_FORM_KEY) != project.project_id:
        return
    with st.container(key="hub_naver_form_box"):
        _render_naver_form_fields(project)


def _render_naver_form_fields(project: Project) -> None:
    changing = bool(project.naver_game_url)
    with st.form(key=f"hub_naver_form_{project.project_id}", border=False):
        link_column, submit_column, cancel_column = st.columns([6, 1, 1], vertical_alignment="bottom")
        with link_column:
            url = st.text_input(
                "바꿀 네이버 경기 링크" if changing else "네이버 경기 링크",
                key=_NAVER_INPUT_KEY,
                placeholder=NAVER_URL_EXAMPLE,
            )
        with submit_column:
            submitted = st.form_submit_button(
                "변경" if changing else "연결",
                type="primary",
                use_container_width=True,
            )
        with cancel_column:
            cancelled = st.form_submit_button("취소", type="secondary", use_container_width=True)
    if cancelled:
        _close_naver_form()
        st.rerun()
    if submitted:
        _connect_naver(project, url)
    error = st.session_state.get(_NAVER_ERROR_KEY)
    if isinstance(error, str) and error:
        st.error(error)
        st.caption(
            f"링크는 이런 모양이어야 합니다: {NAVER_URL_EXAMPLE} "
            "링크가 맞는데도 안 되면 잠시 뒤 다시 시도해 주세요."
        )


def _open_naver_form(project_id: str) -> None:
    st.session_state[_NAVER_FORM_KEY] = project_id
    st.session_state.pop(_NAVER_ERROR_KEY, None)
    st.session_state.pop(_NAVER_INPUT_KEY, None)
    st.rerun()


def _close_naver_form() -> None:
    st.session_state.pop(_NAVER_FORM_KEY, None)
    st.session_state.pop(_NAVER_ERROR_KEY, None)
    st.session_state.pop(_NAVER_INPUT_KEY, None)


def _connect_naver(project: Project, url: str) -> None:
    cleaned = url.strip()
    changing = bool(project.naver_game_url)
    if not cleaned:
        st.session_state[_NAVER_ERROR_KEY] = "네이버 경기 링크를 입력해 주세요."
        return
    try:
        with st.spinner("경기 정보를 불러오는 중입니다."):
            game = load_game(cleaned)
        connect_naver_game(
            project.project_id,
            cleaned,
            game.timeline,
            game.highlight_ids,
            roster_people(game),
            event_title=game.event_title,
            event_date=game.event_date,
        )
    except RuntimeError as error:
        st.session_state[_NAVER_ERROR_KEY] = str(error)
        return
    except Exception:
        logger.exception("네이버 경기 연결 실패")
        st.session_state[_NAVER_ERROR_KEY] = "네이버 경기 데이터를 가져오지 못했습니다."
        return
    _close_naver_form()
    people = len(roster_people(game))
    action = "바꿨습니다" if changing else "연결했습니다"
    st.session_state.hub_notice = (
        "success",
        f"네이버 경기를 {action}. 타임라인 {len(game.timeline)}건 · 선수 {people}명을 불러왔습니다.",
    )
    st.rerun()


def _render_photo_import(project: Project) -> None:
    if not project.naver_game_url:
        return
    with st.container(border=True, key="card_naver_photos"):
        st.markdown(
            '<div class="ctx-task-title">네이버 스포츠 사진</div>'
            '<div class="ctx-task-text">연결한 경기의 네이버 포토 앨범을 찾아 사진을 내 드라이브 사진 폴더 안의 '
            f'"{IMPORT_FOLDER_NAME}" 폴더에 넣습니다. 이미 넣은 사진은 건너뜁니다.</div>',
            unsafe_allow_html=True,
        )
        connected = inspect_drive_connection().status is DriveConnectionStatus.CONNECTED
        if not project.source_folder_id:
            st.caption("사진 폴더가 없습니다. 사진 검색 화면에서 드라이브 폴더를 연결한 뒤 다시 와 주세요.")
        elif not connected:
            st.caption(_DRIVE_CONNECT_HINT)
        can_run = bool(project.source_folder_id) and connected
        if st.button("네이버 사진 가져오기", key="hub_naver_photo_import", type="secondary", disabled=not can_run):
            _run_photo_import(project)
        _render_photo_result(project)


def _run_photo_import(project: Project) -> None:
    st.session_state.pop(_PHOTO_RESULT_KEY, None)
    try:
        service = _saved_drive_service()
        with st.spinner("네이버 포토 앨범을 찾는 중입니다."):
            album = load_game_album(project.naver_game_url)
        bar = st.progress(0.0, text=f"앨범 '{album.title}' · 사진 {len(album.photos)}장")

        def on_progress(done: int, total: int) -> None:
            bar.progress(min(1.0, done / total) if total else 1.0, text=f"사진 옮기는 중 {done}/{total}")

        result = import_album_photos(service, project.source_folder_id, album, progress=on_progress)
    except (DriveLoginRequiredError, InsufficientScopeError, CredentialsMissingError) as error:
        st.session_state[_PHOTO_RESULT_KEY] = (project.project_id, "error", str(error), "")
        return
    except RuntimeError as error:
        st.session_state[_PHOTO_RESULT_KEY] = (project.project_id, "error", str(error), "")
        return
    except Exception as error:
        logger.exception("네이버 사진 가져오기 실패")
        st.session_state[_PHOTO_RESULT_KEY] = (
            project.project_id,
            "error",
            f"네이버 사진을 가져오지 못했습니다: {error}",
            "",
        )
        return
    st.session_state[_PHOTO_RESULT_KEY] = (
        project.project_id,
        "done",
        _photo_result_text(album.title, result),
        result.folder_id,
    )
    if result.failed:
        logger.warning("네이버 사진 %d장 실패: %s", len(result.failed), "; ".join(result.failed[:5]))


def _photo_result_text(album_title: str, result: ImportResult) -> str:
    text = f"'{album_title}' 사진 {result.uploaded}장을 올렸습니다."
    if result.skipped:
        text += f" 이미 있던 {result.skipped}장은 건너뛰었습니다."
    if result.failed:
        text += f" {len(result.failed)}장은 올리지 못했습니다. 다시 누르면 못 올린 사진만 다시 시도합니다."
    return text


def _render_photo_result(project: Project) -> None:
    saved = st.session_state.get(_PHOTO_RESULT_KEY)
    if not (isinstance(saved, tuple) and len(saved) == 4 and saved[0] == project.project_id):
        return
    _, kind, message, folder_id = saved
    if kind == "error":
        st.error(message)
        return
    st.success(message)
    st.markdown(
        '<span class="ctx-link">'
        f'<a href="https://drive.google.com/drive/folders/{escape(folder_id, quote=True)}" target="_blank" '
        f'rel="noopener noreferrer">드라이브의 "{IMPORT_FOLDER_NAME}" 폴더 열기</a></span>',
        unsafe_allow_html=True,
    )


def _saved_drive_service():
    """저장된 로그인만 쓴다. 브라우저 로그인은 오른쪽 위 연결 버튼에서만 시작한다."""
    credentials = st.session_state.get("drive_credentials")
    service = st.session_state.get("drive_service")
    if credentials is not None and service is not None and credentials.valid:
        return service
    credentials = load_saved_credentials()
    service = build_drive_service(credentials)
    st.session_state.drive_credentials = credentials
    st.session_state.drive_service = service
    return service


def _folder_html(project: Project) -> str:
    if not project.source_folder_id:
        return '<span class="ctx-muted">연결 안 됨</span>'
    folder_id = escape(project.source_folder_id, quote=True)
    return (
        '<span class="ctx-link">'
        f'<a href="https://drive.google.com/drive/folders/{folder_id}" target="_blank" '
        'rel="noopener noreferrer">드라이브에서 열기</a></span>'
    )


def _naver_html(project: Project) -> str:
    if not project.naver_game_url:
        return '<span class="ctx-muted">연결 안 됨</span>'
    return (
        '<span class="ctx-link">'
        f'<a href="{escape(project.naver_game_url, quote=True)}" target="_blank" '
        'rel="noopener noreferrer">경기 보기</a></span>'
    )


def _render_task_card(page_key: str, title: str, description: str, button_label: str) -> None:
    with st.container(border=True, key=f"card_task_{page_key}"):
        st.markdown(
            f'<div class="ctx-task-title">{title}</div><div class="ctx-task-text">{description}</div>',
            unsafe_allow_html=True,
        )
        if st.button(button_label, key=f"open_{page_key}", type="tertiary"):
            _open_page(page_key)


def _render_delete(project: Project) -> None:
    if st.session_state.get("confirm_delete") is True:
        st.warning(f'"{project.name}" 프로젝트를 삭제하시겠습니까?')
        with st.container(horizontal=True):
            if st.button("삭제", key="confirm_delete_yes", type="secondary"):
                delete_project(project.project_id)
                st.session_state.pop("active_project_id", None)
                st.session_state.pop("confirm_delete", None)
                st.success(f'"{project.name}" 프로젝트를 삭제했습니다.')
                st.rerun()
            if st.button("취소", key="confirm_delete_no", type="primary"):
                st.session_state.pop("confirm_delete", None)
                st.rerun()
        return
    if st.button("프로젝트 삭제", key="delete_project", type="tertiary"):
        st.session_state.confirm_delete = True
        st.rerun()


def _open_page(page_key: str) -> None:
    target = _targets.get(page_key)
    if target is None:
        st.error("이동할 화면을 찾지 못했습니다.")
        return
    st.switch_page(target)


def _sport_name(sport_id: str) -> str:
    sport = find_sport(sport_id)
    if sport is None:
        return "종목을 찾지 못했습니다."
    return sport.name
