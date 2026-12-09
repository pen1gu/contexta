"""오른쪽 위 헤더의 구글 드라이브 연결 버튼."""

from __future__ import annotations

import logging

import streamlit as st

from contexta.auth import (
    CredentialsMissingError,
    DriveConnection,
    DriveConnectionStatus,
    build_drive_service,
    disconnect_drive,
    fetch_drive_account_email,
    inspect_drive_connection,
    load_credentials,
    load_saved_credentials,
)

logger = logging.getLogger(__name__)

_EMAIL_CACHE_KEY = "drive_account_email"
_NOTICE_KEY = "drive_connection_notice"
_SESSION_DRIVE_KEYS = ("drive_credentials", "drive_service", _EMAIL_CACHE_KEY)

_LABELS = {
    DriveConnectionStatus.NOT_CONNECTED: "구글 드라이브 연결",
    DriveConnectionStatus.CONNECTED: "드라이브 연결됨",
    DriveConnectionStatus.RECONNECT_NEEDED: "드라이브 다시 연결 필요",
}

def render_drive_connection() -> None:
    connection = inspect_drive_connection()
    email = _account_email(connection)
    notice = st.session_state.pop(_NOTICE_KEY, None)
    if isinstance(notice, tuple) and len(notice) == 2:
        kind, message = notice
        st.toast(message, icon=":material/check_circle:" if kind == "success" else ":material/warning:")
    label = _LABELS[connection.status]
    if connection.status is DriveConnectionStatus.CONNECTED and email:
        label = f"{label} · {email}"
    with st.container(key="drive_connection"):
        with st.popover(label, key=f"drive_connection_popover_{connection.status.value}"):
            _render_popover_body(connection, email)


def _render_popover_body(connection: DriveConnection, email: str | None) -> None:
    if not connection.credentials_file_exists:
        st.warning(
            "credentials.json이 프로젝트 루트에 없습니다. "
            "Google Cloud에서 받은 OAuth 클라이언트 JSON을 저장해야 연결할 수 있습니다."
        )

    if connection.status is DriveConnectionStatus.CONNECTED:
        st.markdown(f"**연결됨**{f' · {email}' if email else ''}")
        st.caption("사진 검색과 인물별 폴더 저장에 이 계정의 구글 드라이브를 사용합니다.")
    elif connection.status is DriveConnectionStatus.RECONNECT_NEEDED:
        st.markdown("**다시 연결 필요**")
        st.caption(
            "저장된 로그인에 드라이브 전체 권한이 없습니다. "
            "'다시 연결'을 누르면 저장된 로그인을 지우고 Google 로그인을 새로 진행합니다."
        )
    else:
        st.markdown("**연결 안 됨**")
        st.caption("연결하면 브라우저에서 Google 로그인 창이 열립니다.")

    connect_label = (
        "다시 연결"
        if connection.status is DriveConnectionStatus.RECONNECT_NEEDED
        else "구글 드라이브 연결"
    )
    if connection.status is not DriveConnectionStatus.CONNECTED:
        if st.button(
            connect_label,
            key="drive_connect_button",
            type="primary",
            disabled=not connection.credentials_file_exists,
        ):
            _connect(reset=connection.status is DriveConnectionStatus.RECONNECT_NEEDED)

    if connection.token_exists:
        if st.button("연결 해제 / 다른 계정", key="drive_disconnect_button"):
            _disconnect()


def saved_drive_session():
    """저장된 로그인으로 (service, credentials)를 돌려준다. 브라우저 로그인은 열지 않는다."""
    credentials = st.session_state.get("drive_credentials")
    service = st.session_state.get("drive_service")
    if credentials is not None and service is not None and credentials.valid:
        return service, credentials
    credentials = load_saved_credentials()
    service = build_drive_service(credentials)
    st.session_state.drive_credentials = credentials
    st.session_state.drive_service = service
    return service, credentials


def _connect(reset: bool) -> None:
    if reset:
        _clear_saved_login()
    try:
        with st.spinner("브라우저에서 Google 로그인을 진행해 주세요..."):
            credentials = load_credentials()
            service = build_drive_service(credentials)
    except CredentialsMissingError as error:
        st.session_state[_NOTICE_KEY] = ("error", str(error))
    except Exception as error:
        logger.exception("구글 드라이브 연결 실패")
        st.session_state[_NOTICE_KEY] = ("error", f"구글 드라이브에 연결하지 못했습니다: {error}")
    else:
        st.session_state.drive_credentials = credentials
        st.session_state.drive_service = service
        email = fetch_drive_account_email(service)
        if email:
            st.session_state[_EMAIL_CACHE_KEY] = email
        else:
            st.session_state.pop(_EMAIL_CACHE_KEY, None)
        st.session_state[_NOTICE_KEY] = (
            "success",
            f"구글 드라이브에 연결했습니다{f' · {email}' if email else ''}.",
        )
    st.rerun()


def _disconnect() -> None:
    _clear_saved_login()
    st.session_state[_NOTICE_KEY] = (
        "success",
        "구글 드라이브 연결을 해제했습니다. 다른 계정으로 연결하려면 '구글 드라이브 연결'을 눌러 주세요.",
    )
    st.rerun()


def _clear_saved_login() -> None:
    disconnect_drive()
    for key in _SESSION_DRIVE_KEYS:
        st.session_state.pop(key, None)


def _account_email(connection: DriveConnection) -> str | None:
    if connection.status is not DriveConnectionStatus.CONNECTED:
        return None
    if connection.email:
        return connection.email
    cached = st.session_state.get(_EMAIL_CACHE_KEY)
    if isinstance(cached, str) and cached:
        return cached
    service = st.session_state.get("drive_service")
    if service is None:
        try:
            credentials = load_saved_credentials()
            service = build_drive_service(credentials)
        except Exception:
            return None
        st.session_state.drive_credentials = credentials
        st.session_state.drive_service = service
    email = fetch_drive_account_email(service)
    if email:
        st.session_state[_EMAIL_CACHE_KEY] = email
    return email
