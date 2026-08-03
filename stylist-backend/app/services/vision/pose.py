# """
# Pose landmark extraction via MediaPipe Tasks PoseLandmarker.

# Exposes one function, get_landmarks(), returning just the four points
# measurements.py needs (left/right shoulder, left/right hip) in pixel
# coordinates — callers never touch the MediaPipe API directly.

# Model file setup: see models/README.md — this needs
# models/pose_landmarker.task (curl instructions there).
# """
# import os
# from dataclasses import dataclass

# import numpy as np
# import mediapipe as mp
# from mediapipe.tasks.python import vision as mp_vision
# from mediapipe.tasks.python.core.base_options import BaseOptions

# from app.core.config import settings


# class PoseDetectionError(Exception):
#     """Raised when no confident, front-facing pose can be found."""


# @dataclass
# class BodyLandmarks:
#     left_shoulder: np.ndarray   # [x_px, y_px]
#     right_shoulder: np.ndarray
#     left_hip: np.ndarray
#     right_hip: np.ndarray


# _landmarker = None


# def _get_landmarker() -> mp_vision.PoseLandmarker:
#     global _landmarker
#     if _landmarker is None:
#         model_path = settings.POSE_LANDMARKER_MODEL_PATH
#         if not os.path.exists(model_path):
#             raise PoseDetectionError(
#                 f"Pose model not found at {model_path}. "
#                 "Run scripts/download_models.sh first (see models/README.md)."
#             )
#         options = mp_vision.PoseLandmarkerOptions(
#             base_options=BaseOptions(model_asset_path=model_path),
#             running_mode=mp_vision.RunningMode.IMAGE,
#             num_poses=1,
#             min_pose_detection_confidence=0.5,
#             min_pose_presence_confidence=0.5,
#         )
#         _landmarker = mp_vision.PoseLandmarker.create_from_options(options)
#     return _landmarker


# def get_landmarks(image_rgb: np.ndarray) -> BodyLandmarks:
#     h, w = image_rgb.shape[:2]
#     mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=image_rgb)
#     result = _get_landmarker().detect(mp_image)

#     if not result.pose_landmarks:
#         raise PoseDetectionError(
#             "No person detected — ask the user for a clearer, front-facing, full-body photo"
#         )

#     lm = result.pose_landmarks[0]  # first (only, since num_poses=1) detected person
#     L = mp_vision.PoseLandmark

#     def px(landmark_idx: int) -> np.ndarray:
#         p = lm[landmark_idx]
#         return np.array([p.x * w, p.y * h])

#     return BodyLandmarks(
#         left_shoulder=px(L.LEFT_SHOULDER),
#         right_shoulder=px(L.RIGHT_SHOULDER),
#         left_hip=px(L.LEFT_HIP),
#         right_hip=px(L.RIGHT_HIP),
#     )

"""
Pose landmark extraction via MediaPipe Tasks PoseLandmarker.

Exposes one function, get_landmarks(), returning just the four points
measurements.py needs (left/right shoulder, left/right hip) in pixel
coordinates — callers never touch the MediaPipe API directly.

Model file setup: see models/README.md — this needs
models/pose_landmarker.task (curl instructions there).
"""
import os
from dataclasses import dataclass

import numpy as np
import mediapipe as mp
from mediapipe.tasks.python import vision as mp_vision
from mediapipe.tasks.python.core.base_options import BaseOptions

from app.core.config import settings


class PoseDetectionError(Exception):
    """Raised when no confident, front-facing pose can be found."""


@dataclass
class BodyLandmarks:
    left_shoulder: np.ndarray   # [x_px, y_px]
    right_shoulder: np.ndarray
    left_hip: np.ndarray
    right_hip: np.ndarray


_landmarker = None


def _get_landmarker() -> mp_vision.PoseLandmarker:
    global _landmarker
    if _landmarker is None:
        model_path = settings.POSE_LANDMARKER_MODEL_PATH
        if not os.path.exists(model_path):
            raise PoseDetectionError(
                f"Pose model not found at {model_path}. "
                "Run scripts/download_models.sh first (see models/README.md)."
            )
        options = mp_vision.PoseLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=model_path),
            running_mode=mp_vision.RunningMode.IMAGE,
            num_poses=1,
            min_pose_detection_confidence=0.5,
            min_pose_presence_confidence=0.5,
        )
        _landmarker = mp_vision.PoseLandmarker.create_from_options(options)
    return _landmarker


def get_landmarks(image_rgb: np.ndarray) -> BodyLandmarks:
    h, w = image_rgb.shape[:2]
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=image_rgb)
    result = _get_landmarker().detect(mp_image)

    if not result.pose_landmarks:
        raise PoseDetectionError(
            "No person detected — ask the user for a clearer, front-facing, full-body photo"
        )

    lm = result.pose_landmarks[0]  # first (only, since num_poses=1) detected person
    L = mp_vision.PoseLandmark

    def px(landmark_idx: int) -> np.ndarray:
        p = lm[landmark_idx]
        return np.array([p.x * w, p.y * h])

    return BodyLandmarks(
        left_shoulder=px(L.LEFT_SHOULDER),
        right_shoulder=px(L.RIGHT_SHOULDER),
        left_hip=px(L.LEFT_HIP),
        right_hip=px(L.RIGHT_HIP),
    )