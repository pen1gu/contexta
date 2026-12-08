"""데스크톱 OAuth. import만으로는 브라우저를 열지 않는다."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import Path

import httplib2
from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_httplib2 import AuthorizedHttp
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/drive"]
PROJECT_ROOT = Path(__file__).resolve().parents[2]
CREDENTIALS_PATH = PROJECT_ROOT / "credentials.json"
TOKEN_PATH = PROJECT_ROOT / "token.json"
_DRIVE_HTTP_TIMEOUT_SECONDS = 60


class InsufficientScopeError(Exception):
    """저장된 토큰이 필요한 권한을 갖고 있지 않을 때."""

    def __init__(self) -> None:
        super().__init__(
            "Google Drive 권한이 부족합니다. "
            "화면 오른쪽 위의 '구글 드라이브 연결'에서 '연결 해제 / 다른 계정'을 누른 뒤 "
            "다시 연결해 주세요."
        )


class DriveLoginRequiredError(Exception):
    """저장된 로그인이 없어 브라우저 로그인 없이는 드라이브를 쓸 수 없을 때."""

    def __init__(self) -> None:
        super().__init__(
            "구글 드라이브가 연결되어 있지 않습니다. "
            "화면 오른쪽 위의 '구글 드라이브 연결' 버튼으로 먼저 연결해 주세요."
        )


class DriveConnectionStatus(str, Enum):
    NOT_CONNECTED = "not_connected"
    CONNECTED = "connected"
    RECONNECT_NEEDED = "reconnect_needed"


@dataclass(frozen=True)
class DriveConnection:
    status: DriveConnectionStatus
    credentials_file_exists: bool
    token_exists: bool
    email: str | None = None


class CredentialsMissingError(FileNotFoundError):
    """루트에 credentials.json이 없을 때."""

    def __init__(self) -> None:
        super().__init__(
            "credentials.json 이 프로젝트 루트에 없습니다. "
            "Google Cloud에서 Drive API를 켜고, OAuth 클라이언트를 데스크톱 앱으로 만든 뒤 "
            "받은 JSON을 루트의 credentials.json 으로 저장해 주세요."
        )


def ensure_credentials_file() -> None:
    if not CREDENTIALS_PATH.is_file():
        raise CredentialsMissingError()


def load_credentials() -> Credentials:
    """token.json이 유효하면 브라우저를 열지 않는다. 없거나 만료·취소면 로컬 서버로 동의받는다."""
    ensure_credentials_file()
    credentials = _read_token()
    if credentials and credentials.valid:
        _check_scopes(credentials)
        return credentials
    if credentials and credentials.expired and credentials.refresh_token:
        try:
            credentials.refresh(Request())
        except RefreshError:
            credentials = None
        else:
            _check_scopes(credentials)
            _write_token(credentials)
            return credentials
    flow = InstalledAppFlow.from_client_secrets_file(str(CREDENTIALS_PATH), SCOPES)
    credentials = flow.run_local_server(port=0, prompt="consent")
    _write_token(credentials)
    return credentials


def load_saved_credentials() -> Credentials:
    """저장된 token.json만 쓴다. 없거나 갱신할 수 없으면 브라우저를 열지 않고 오류를 낸다."""
    ensure_credentials_file()
    credentials = _read_token()
    if credentials is None:
        raise DriveLoginRequiredError()
    if credentials.valid:
        _check_scopes(credentials)
        return credentials
    if credentials.expired and credentials.refresh_token:
        try:
            credentials.refresh(Request())
        except RefreshError as error:
            raise DriveLoginRequiredError() from error
        _check_scopes(credentials)
        _write_token(credentials)
        return credentials
    raise DriveLoginRequiredError()


def inspect_drive_connection() -> DriveConnection:
    """저장된 파일만 보고 연결 상태를 판단한다. 네트워크 요청이나 브라우저 로그인은 하지 않는다."""
    credentials_file_exists = CREDENTIALS_PATH.is_file()
    token_exists = TOKEN_PATH.is_file()
    credentials = _read_token()
    if credentials is None:
        status = DriveConnectionStatus.NOT_CONNECTED
    else:
        try:
            _check_scopes(credentials)
        except InsufficientScopeError:
            status = DriveConnectionStatus.RECONNECT_NEEDED
        else:
            usable = credentials.valid or bool(credentials.refresh_token)
            status = (
                DriveConnectionStatus.CONNECTED if usable else DriveConnectionStatus.NOT_CONNECTED
            )
    email = None
    if credentials is not None and status is DriveConnectionStatus.CONNECTED:
        email = getattr(credentials, "account", None) or None
    return DriveConnection(
        status=status,
        credentials_file_exists=credentials_file_exists,
        token_exists=token_exists,
        email=email,
    )


def disconnect_drive() -> None:
    """저장된 로그인(token.json)을 지운다."""
    TOKEN_PATH.unlink(missing_ok=True)


def fetch_drive_account_email(service) -> str | None:
    """Drive about.get으로 로그인한 계정 이메일을 가져온다. 실패하면 None."""
    try:
        about = service.about().get(fields="user(emailAddress)").execute()
    except Exception:
        return None
    user = about.get("user") if isinstance(about, dict) else None
    if not isinstance(user, dict):
        return None
    email = user.get("emailAddress")
    return email if isinstance(email, str) and email else None


def _check_scopes(credentials: Credentials) -> None:
    """토큰이 필요한 권한을 갖고 있는지 확인한다."""
    # None이면 권한 정보가 없어 확인할 수 없으므로 넘어간다.
    # 빈 리스트는 부여된 권한이 없다는 뜻이므로 아래에서 오류가 난다.
    # 갱신 응답에 실제 부여된 권한이 있으면 그것을 우선 본다.
    scopes = getattr(credentials, "granted_scopes", None) or credentials.scopes
    if scopes is None:
        return
    
    has_full_scope = "https://www.googleapis.com/auth/drive" in scopes
    
    if not has_full_scope:
        raise InsufficientScopeError()


def access_token(credentials: Credentials) -> str:
    if credentials.valid and credentials.token:
        return credentials.token
    return refresh_access_token(credentials)


def refresh_access_token(credentials: Credentials) -> str:
    if not credentials.refresh_token:
        raise RefreshError("리프레시 토큰이 없어 액세스 토큰을 갱신할 수 없습니다.")
    credentials.refresh(Request())
    if not credentials.token:
        raise RefreshError("갱신된 액세스 토큰이 비어 있습니다.")
    _write_token(credentials)
    return credentials.token


def build_drive_service(credentials: Credentials):
    authorized_http = AuthorizedHttp(
        credentials,
        http=httplib2.Http(timeout=_DRIVE_HTTP_TIMEOUT_SECONDS),
    )
    return build("drive", "v3", http=authorized_http, cache_discovery=False)


def _read_token() -> Credentials | None:
    if not TOKEN_PATH.is_file():
        return None
    try:
        # SCOPES를 넘기면 토큰에 저장된 실제 권한을 덮어써서 예전 읽기 전용 토큰도
        # 전체 권한처럼 보인다. 그래서 파일에 적힌 권한을 그대로 읽는다.
        return Credentials.from_authorized_user_file(str(TOKEN_PATH))
    except (ValueError, OSError):
        return None


def _write_token(credentials: Credentials) -> None:
    TOKEN_PATH.write_text(credentials.to_json(), encoding="utf-8")
