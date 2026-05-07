"""Camera discovery helpers for OpenCV on Windows."""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Optional, Tuple

try:
    import cv2
except ImportError:
    cv2 = None


AUTO_CAMERA_VALUES = {None, "auto", "AUTO", -1}
DEFAULT_SCAN_INDICES = range(10)


@dataclass
class CameraInfo:
    cap: object
    index: int
    backend_name: str
    frame_shape: Optional[Tuple[int, ...]] = None


def _backend_options():
    if cv2 is None:
        return []

    options = []
    if hasattr(cv2, "CAP_DSHOW"):
        options.append((cv2.CAP_DSHOW, "DirectShow"))
    if hasattr(cv2, "CAP_MSMF"):
        options.append((cv2.CAP_MSMF, "Media Foundation"))
    options.append((None, "Default"))
    return options


def _candidate_indices(preferred_index):
    if preferred_index in AUTO_CAMERA_VALUES:
        return list(DEFAULT_SCAN_INDICES)

    try:
        preferred = int(preferred_index)
    except (TypeError, ValueError):
        preferred = 0

    indices = [preferred]
    indices.extend(i for i in DEFAULT_SCAN_INDICES if i != preferred)
    return indices


def _open_capture(index, backend):
    if backend is None:
        return cv2.VideoCapture(index)
    return cv2.VideoCapture(index, backend)


def _read_test_frame(cap, timeout=1.5):
    deadline = time.time() + timeout

    while time.time() < deadline:
        ret, frame = cap.read()
        if ret and frame is not None and getattr(frame, "size", 0) > 0:
            return frame
        time.sleep(0.05)

    return None


def open_camera(camera_index="auto", *, verbose=True):
    """Open the first usable camera and verify that it returns frames."""
    if cv2 is None:
        raise ImportError("OpenCV (cv2) er ikke installeret. Kor: pip install opencv-python")

    errors = []
    for index in _candidate_indices(camera_index):
        for backend, backend_name in _backend_options():
            cap = _open_capture(index, backend)
            if not cap.isOpened():
                cap.release()
                errors.append(f"index {index} med {backend_name}: kunne ikke abnes")
                continue

            frame = _read_test_frame(cap)
            if frame is not None:
                if verbose:
                    print(f"[CAMERA] Fundet kamera index {index} med {backend_name} ({frame.shape[1]}x{frame.shape[0]})")
                return CameraInfo(cap=cap, index=index, backend_name=backend_name, frame_shape=frame.shape)

            cap.release()
            errors.append(f"index {index} med {backend_name}: abnede, men gav ingen frames")

    details = "\n".join(f"  - {error}" for error in errors[-12:])
    raise RuntimeError(
        "Kunne ikke finde et brugbart kamera.\n"
        "Luk apps som Teams/Discord/Camera, tjek Windows kamera-tilladelser, og prov igen.\n"
        f"Seneste forsog:\n{details}"
    )


def scan_available_cameras():
    """Return all camera/backend combinations that can return a frame."""
    if cv2 is None:
        raise ImportError("OpenCV (cv2) er ikke installeret. Kor: pip install opencv-python")

    found = []
    for index in DEFAULT_SCAN_INDICES:
        for backend, backend_name in _backend_options():
            cap = _open_capture(index, backend)
            if not cap.isOpened():
                cap.release()
                continue

            frame = _read_test_frame(cap, timeout=0.8)
            cap.release()
            if frame is not None:
                found.append((index, backend_name, frame.shape))

    return found
