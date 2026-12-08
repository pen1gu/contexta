"""Drive 권한 scope 테스트"""

import pytest

from contexta.auth import InsufficientScopeError, _check_scopes


class MockCredentials:
    def __init__(self, scopes):
        self.scopes = scopes


def test_check_scopes_drive_전체_권한_있으면_통과():
    """drive 전체 권한이 있으면 통과한다."""
    creds = MockCredentials(["https://www.googleapis.com/auth/drive"])
    _check_scopes(creds)  # 예외가 발생하지 않아야 함


def test_check_scopes_readonly만_있으면_오류():
    """drive.readonly만 있으면 InsufficientScopeError를 발생시킨다."""
    creds = MockCredentials(["https://www.googleapis.com/auth/drive.readonly"])
    
    with pytest.raises(InsufficientScopeError, match="권한이 부족합니다"):
        _check_scopes(creds)


def test_check_scopes_drive_file만_있으면_오류():
    """drive.file만 있으면 InsufficientScopeError를 발생시킨다."""
    creds = MockCredentials(["https://www.googleapis.com/auth/drive.file"])
    
    with pytest.raises(InsufficientScopeError, match="권한이 부족합니다"):
        _check_scopes(creds)


def test_check_scopes_scopes가_없으면_통과():
    """scopes 속성이 None이면 통과한다 (체크하지 않음)."""
    creds = MockCredentials(None)
    _check_scopes(creds)  # 예외가 발생하지 않아야 함


def test_check_scopes_빈_리스트면_오류():
    """scopes가 빈 리스트면 InsufficientScopeError를 발생시킨다."""
    creds = MockCredentials([])
    
    with pytest.raises(InsufficientScopeError, match="권한이 부족합니다"):
        _check_scopes(creds)


def test_check_scopes_다른_권한만_있으면_오류():
    """Drive 권한이 하나도 없으면 InsufficientScopeError를 발생시킨다."""
    creds = MockCredentials([
        "https://www.googleapis.com/auth/gmail.readonly",
        "https://www.googleapis.com/auth/calendar",
    ])
    
    with pytest.raises(InsufficientScopeError, match="권한이 부족합니다"):
        _check_scopes(creds)
