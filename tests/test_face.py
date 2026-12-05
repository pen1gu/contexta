import os
import sys
import types
from unittest.mock import patch

import pytest

from contexta.face import (
    DETECTOR_BACKEND,
    MODEL_NAME,
    NoFaceError,
    _represent,
    any_face_matches,
    is_same_person,
    prepare_models,
    select_largest_face,
)

THRESHOLD = 0.55


def test_select_largest_face_면적이_가장_큰_얼굴을_고른다():
    facial_areas = [
        {"w": 100, "h": 1},
        {"w": 9, "h": 12},
    ]
    assert select_largest_face(facial_areas) == {"w": 9, "h": 12}


def test_select_largest_face_빈_목록이면_재업로드를_요구한다():
    with pytest.raises(NoFaceError, match="다시 업로드"):
        select_largest_face([])


def test_is_same_person_거리_0_55_이하면_같은_사람():
    assert is_same_person(THRESHOLD, THRESHOLD) is True
    assert is_same_person(0.2, THRESHOLD) is True


def test_is_same_person_거리_0_55_초과면_다른_사람():
    assert is_same_person(0.56, THRESHOLD) is False


def test_any_face_matches_여러_얼굴_중_하나만_가까우면_매칭():
    assert any_face_matches([0.9, THRESHOLD, 0.8], THRESHOLD) is True


def test_any_face_matches_모두_임계값을_넘으면_불일치():
    assert any_face_matches([0.9, 0.56, 0.8], THRESHOLD) is False


def test_represent_이미_0_9여도_점수_기준을_0_8로_설정한다():
    seen = {}

    def represent(**kwargs):
        seen["yunet_score_threshold"] = os.environ.get("yunet_score_threshold")
        return []

    fake_module = types.ModuleType("deepface")
    fake_module.DeepFace = types.SimpleNamespace(represent=represent)
    previous = os.environ.get("yunet_score_threshold")
    os.environ["yunet_score_threshold"] = "0.9"
    try:
        with (
            patch("contexta.face._decode_bgr", return_value=object()),
            patch("contexta.face._patch_deepface_logger"),
            patch.dict(sys.modules, {"deepface": fake_module}),
        ):
            _represent(b"image")
    finally:
        if previous is None:
            os.environ.pop("yunet_score_threshold", None)
        else:
            os.environ["yunet_score_threshold"] = previous
    assert seen["yunet_score_threshold"] == "0.8"


def test_prepare_models_검출_다음_인식_모델을_빌드하고_각_단계_전에_콜백한다():
    events = []

    def build_model(model_name, task="facial_recognition"):
        events.append(("build", model_name, task))

    def on_stage(stage):
        events.append(("stage", stage))

    fake_module = types.ModuleType("deepface")
    fake_module.DeepFace = types.SimpleNamespace(build_model=build_model)
    with (
        patch("contexta.face._configure_deepface"),
        patch.dict(sys.modules, {"deepface": fake_module}),
    ):
        prepare_models(on_stage)

    assert events == [
        ("stage", "detector"),
        ("build", DETECTOR_BACKEND, "face_detector"),
        ("stage", "recognizer"),
        ("build", MODEL_NAME, "facial_recognition"),
    ]
