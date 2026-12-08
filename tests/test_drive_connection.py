"""구글 드라이브 연결 상태 판단 테스트"""

import json

import pytest

from contexta import auth
from contexta.auth import (
    DriveConnectionStatus,
    DriveLoginRequiredError,
    disconnect_drive,
    fetch_drive_account_email,
    inspect_drive_connection,
    load_saved_credentials,
)

_BASE = {"client_id": "x", "client_secret": "y", "refresh_token": "z", "token": "t"}
_FULL = "https://www.googleapis.com/auth/drive"
_READONLY = "https://www.googleapis.com/auth/drive.readonly"


@pytest.fixture
def paths(tmp_path, monkeypatch):
    credentials = tmp_path / "credentials.json"
    token = tmp_path / "token.json"
    credentials.write_text("{}", encoding="utf-8")
    monkeypatch.setattr(auth, "CREDENTIALS_PATH", credentials)
    monkeypatch.setattr(auth, "TOKEN_PATH", token)

    def no_browser(*args, **kwargs):
        raise AssertionError("브라우저 로그인을 시작하면 안 됩니다")

    monkeypatch.setattr(auth.InstalledAppFlow, "from_client_secrets_file", no_browser)
    return credentials, token


def _write_token(path, scopes=None):
    info = dict(_BASE)
    if scopes is not None:
        info["scopes"] = scopes
    path.write_text(json.dumps(info), encoding="utf-8")


def test_inspect_drive_connection_토큰_없으면_연결_안_됨(paths):
    connection = inspect_drive_connection()

    assert connection.status is DriveConnectionStatus.NOT_CONNECTED
    assert connection.token_exists is False
    assert connection.credentials_file_exists is True


def test_inspect_drive_connection_전체_권한_토큰이면_연결됨(paths):
    _write_token(paths[1], [_FULL])

    connection = inspect_drive_connection()

    assert connection.status is DriveConnectionStatus.CONNECTED
    assert connection.token_exists is True


def test_inspect_drive_connection_읽기_전용_토큰이면_다시_연결_필요(paths):
    _write_token(paths[1], [_READONLY])

    connection = inspect_drive_connection()

    assert connection.status is DriveConnectionStatus.RECONNECT_NEEDED


def test_inspect_drive_connection_권한_빈_리스트면_다시_연결_필요(paths):
    _write_token(paths[1], [])

    assert inspect_drive_connection().status is DriveConnectionStatus.RECONNECT_NEEDED


def test_inspect_drive_connection_권한_정보_없으면_연결됨(paths):
    _write_token(paths[1])

    assert inspect_drive_connection().status is DriveConnectionStatus.CONNECTED


def test_inspect_drive_connection_깨진_토큰이면_연결_안_됨(paths):
    paths[1].write_text("not json", encoding="utf-8")

    assert inspect_drive_connection().status is DriveConnectionStatus.NOT_CONNECTED


def test_inspect_drive_connection_credentials_없으면_표시(paths):
    paths[0].unlink()

    assert inspect_drive_connection().credentials_file_exists is False


def test_load_saved_credentials_토큰_없으면_브라우저_없이_오류(paths):
    with pytest.raises(DriveLoginRequiredError, match="구글 드라이브 연결"):
        load_saved_credentials()


def test_disconnect_drive_토큰_삭제(paths):
    _write_token(paths[1], [_FULL])

    disconnect_drive()
    disconnect_drive()

    assert not paths[1].exists()
    assert inspect_drive_connection().status is DriveConnectionStatus.NOT_CONNECTED


class _AboutService:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error

    def about(self):
        return self

    def get(self, fields):
        return self

    def execute(self):
        if self.error:
            raise self.error
        return self.response


def test_fetch_drive_account_email_이메일_반환():
    service = _AboutService({"user": {"emailAddress": "photo@example.com"}})

    assert fetch_drive_account_email(service) == "photo@example.com"


def test_fetch_drive_account_email_실패하면_None():
    assert fetch_drive_account_email(_AboutService(error=RuntimeError("boom"))) is None
    assert fetch_drive_account_email(_AboutService({})) is None
