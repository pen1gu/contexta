"""Drive 폴더 생성 및 바로가기 생성 테스트"""

import pytest

from contexta.drive import find_or_create_folder, create_shortcuts_to_folder


def test_find_or_create_folder_존재하면_ID_반환():
    """같은 이름의 폴더가 이미 있으면 그 ID를 반환한다."""
    
    class MockService:
        def __init__(self):
            self.files_calls = []
        
        def files(self):
            return self
        
        def list(self, q, pageSize, fields):
            self.files_calls.append(("list", q))
            return self
        
        def execute(self):
            return {"files": [{"id": "existing-folder-id", "name": "선수A"}]}
    
    service = MockService()
    folder_id = find_or_create_folder(service, "parent-id", "선수A")
    
    assert folder_id == "existing-folder-id"
    assert len(service.files_calls) == 1
    assert "선수A" in service.files_calls[0][1]


def test_find_or_create_folder_없으면_생성():
    """같은 이름의 폴더가 없으면 새로 만든다."""
    
    class MockService:
        def __init__(self):
            self.create_calls = []
        
        def files(self):
            return self
        
        def list(self, q, pageSize, fields):
            return self
        
        def create(self, body, fields):
            self.create_calls.append(body)
            return self
        
        def execute(self):
            if self.create_calls:
                return {"id": "new-folder-id"}
            return {"files": []}
    
    service = MockService()
    folder_id = find_or_create_folder(service, "parent-id", "선수B")
    
    assert folder_id == "new-folder-id"
    assert len(service.create_calls) == 1
    assert service.create_calls[0]["name"] == "선수B"
    assert service.create_calls[0]["parents"] == ["parent-id"]
    assert service.create_calls[0]["mimeType"] == "application/vnd.google-apps.folder"


def test_find_or_create_folder_빈_이름은_오류():
    """폴더 이름이 비어 있으면 오류를 발생시킨다."""
    
    class MockService:
        pass
    
    with pytest.raises(ValueError, match="폴더 이름이 비어 있습니다"):
        find_or_create_folder(MockService(), "parent-id", "")
    
    with pytest.raises(ValueError, match="폴더 이름이 비어 있습니다"):
        find_or_create_folder(MockService(), "parent-id", "   ")


def test_create_shortcuts_to_folder_바로가기_생성():
    """파일들에 대한 바로가기를 대상 폴더에 생성한다."""
    
    class MockService:
        def __init__(self):
            self.create_calls = []
        
        def files(self):
            return self
        
        def list(self, q, pageSize, fields, pageToken=None):
            # 대상 폴더에 이미 있는 파일 목록
            return self
        
        def get(self, fileId, fields):
            # 원본 파일 정보
            return self
        
        def create(self, body, fields):
            self.create_calls.append(body)
            return self
        
        def execute(self):
            # list 호출인 경우
            if hasattr(self, "_list_response"):
                return self._list_response
            # get 호출인 경우
            if hasattr(self, "_get_response"):
                return self._get_response
            # create 호출인 경우
            return {"id": "shortcut-id"}
    
    service = MockService()
    service._list_response = {"files": []}
    service._get_response = {"name": "test.jpg", "mimeType": "image/jpeg"}
    
    created, skipped = create_shortcuts_to_folder(service, ["file-1", "file-2"], "target-folder-id")
    
    assert created == 2
    assert skipped == 0
    assert len(service.create_calls) == 2
    assert service.create_calls[0]["name"] == "test.jpg"
    assert service.create_calls[0]["mimeType"] == "application/vnd.google-apps.shortcut"
    assert service.create_calls[0]["shortcutDetails"]["targetId"] == "file-1"
    assert service.create_calls[0]["parents"] == ["target-folder-id"]


def test_create_shortcuts_to_folder_중복_파일_건너뛰기():
    """대상 폴더에 같은 이름의 파일이 있으면 건너뛴다."""
    
    class MockService:
        def __init__(self):
            self.create_calls = []
            self.get_count = 0
        
        def files(self):
            return self
        
        def list(self, q, pageSize, fields, pageToken=None):
            return self
        
        def get(self, fileId, fields):
            self.get_count += 1
            return self
        
        def create(self, body, fields):
            self.create_calls.append(body)
            return self
        
        def execute(self):
            # list 호출
            if self.get_count == 0:
                return {"files": [{"name": "photo1.jpg"}]}
            # get 호출
            return {"name": "photo1.jpg", "mimeType": "image/jpeg"}
    
    service = MockService()
    
    created, skipped = create_shortcuts_to_folder(service, ["file-1"], "target-folder-id")
    
    assert created == 0
    assert skipped == 1
    assert len(service.create_calls) == 0


def test_create_shortcuts_to_folder_일부_실패해도_계속():
    """개별 바로가기 생성이 실패해도 나머지는 계속 진행한다."""
    
    class MockService:
        def __init__(self):
            self.create_calls = []
            self.get_count = 0
        
        def files(self):
            return self
        
        def list(self, q, pageSize, fields, pageToken=None):
            return self
        
        def get(self, fileId, fields):
            self.get_count += 1
            if fileId == "fail-file":
                raise Exception("Permission denied")
            return self
        
        def create(self, body, fields):
            self.create_calls.append(body)
            return self
        
        def execute(self):
            if self.get_count == 0:
                return {"files": []}
            if self.get_count == 1:
                raise Exception("Permission denied")
            return {"name": f"file{self.get_count}.jpg", "mimeType": "image/jpeg"}
    
    service = MockService()
    
    created, skipped = create_shortcuts_to_folder(
        service, ["fail-file", "ok-file"], "target-folder-id"
    )
    
    # 실패한 파일은 건너뛰고 성공한 파일만 생성됨
    assert created == 1
    assert len(service.create_calls) == 1
