from contexta.drive import list_image_files_in_tree
from contexta.scan import drive_file_link

FOLDER = "application/vnd.google-apps.folder"
SHORTCUT = "application/vnd.google-apps.shortcut"


class _FakeDrive:
    def __init__(self, children, targets=None):
        self.children = children
        self.targets = targets or {}
        self.listed = []
        self._pending = None

    def files(self):
        return self

    def list(self, q, pageSize, fields, pageToken=None):
        folder = q.split("'")[1]
        self.listed.append(folder)
        self._pending = {"files": self.children.get(folder, [])}
        return self

    def get(self, fileId, fields):
        self._pending = self.targets.get(fileId)
        return self

    def execute(self):
        if self._pending is None:
            raise RuntimeError("not found")
        return self._pending


def _image(file_id, name=None):
    return {"id": file_id, "name": name or f"{file_id}.jpg", "mimeType": "image/jpeg", "thumbnailLink": "t"}


def test_list_image_files_in_tree_하위_폴더까지_모은다():
    drive = _FakeDrive(
        {
            "root": [_image("a"), {"id": "naver", "name": "네이버 스포츠 사진", "mimeType": FOLDER}],
            "naver": [_image("b"), {"id": "deep", "mimeType": FOLDER}],
            "deep": [_image("c")],
        }
    )
    assert [f["id"] for f in list_image_files_in_tree(drive, "root")] == ["a", "b", "c"]


def test_list_image_files_in_tree_폴더_순환과_바로가기로_무한_반복하지_않는다():
    drive = _FakeDrive(
        {
            "root": [{"id": "sub", "mimeType": FOLDER}, _image("a")],
            "sub": [
                {"id": "back", "mimeType": SHORTCUT, "shortcutDetails": {"targetId": "root", "targetMimeType": FOLDER}},
                {"id": "self", "mimeType": SHORTCUT, "shortcutDetails": {"targetId": "sub", "targetMimeType": FOLDER}},
            ],
        }
    )
    assert [f["id"] for f in list_image_files_in_tree(drive, "root")] == ["a"]
    assert sorted(drive.listed) == ["root", "sub"]


def test_list_image_files_in_tree_이미지_바로가기는_대상이_없을_때만_넣는다():
    drive = _FakeDrive(
        {
            "root": [
                _image("a"),
                {"id": "s1", "mimeType": SHORTCUT, "shortcutDetails": {"targetId": "a", "targetMimeType": "image/jpeg"}},
                {"id": "s2", "mimeType": SHORTCUT, "shortcutDetails": {"targetId": "x", "targetMimeType": "image/png"}},
                {"id": "s3", "mimeType": SHORTCUT, "shortcutDetails": {"targetId": "gone", "targetMimeType": "image/png"}},
            ]
        },
        targets={"x": {"id": "x", "name": "x.png", "mimeType": "image/png", "thumbnailLink": "t"}},
    )
    assert [f["id"] for f in list_image_files_in_tree(drive, "root")] == ["a", "x"]


def test_drive_file_link_webViewLink가_없으면_ID로_만든다():
    assert drive_file_link({"id": "a", "webViewLink": "https://drive.google.com/file/d/a/view?usp=drivesdk"}).endswith("usp=drivesdk")
    assert drive_file_link({"id": "a"}) == "https://drive.google.com/file/d/a/view"
    assert drive_file_link({}) == ""
