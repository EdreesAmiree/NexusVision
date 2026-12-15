"""MediaPipe Tasks hand landmark detection with per-track adaptive filtering."""
from __future__ import annotations

from dataclasses import dataclass
import time
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
import threading

import numpy as np

from ..config import Settings
from .landmarks import HandState, make_hand_state
from .smoothing import LandmarkSmoother

MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
    "hand_landmarker/float16/1/hand_landmarker.task"
)


@dataclass
class _Track:
    track_id: int
    handedness: str
    last_seen: float
    center: tuple[float, float]
    smoother: LandmarkSmoother
    pinches: tuple[bool, bool, bool] = (False, False, False)
    state: HandState | None = None


class HandTracker:
    """Owns a MediaPipe video-mode graph; input frames remain local."""
    def __init__(self, settings: Settings, cancel_event: threading.Event | None = None) -> None:
        self.settings = settings
        self.cancel_event = cancel_event
        self._landmarker = None
        self._mp = None
        self._tracks: dict[int, _Track] = {}
        self._next_id = 1
        self._last_timestamp_ms = -1

    @staticmethod
    def ensure_model(path: Path, timeout: float = 12 * 60 * 60,
                     cancel_event: threading.Event | None = None) -> Path:
        """Get the official task model, resuming a partial transfer when possible.

        NEXUS sends no camera data; this request is only for the static model.
        A partial ``.download`` file is kept after interruption and resumed with
        HTTP Range on the next launch, so a slow connection does not restart at 0.
        """
        if path.is_file() and path.stat().st_size > 1_000_000:
            return path
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(path.suffix + ".download")
        started = time.monotonic()
        try:
            if cancel_event is not None and cancel_event.is_set():
                raise InterruptedError("model download cancelled")
            offset = temporary.stat().st_size if temporary.exists() else 0
            headers = {"Range": f"bytes={offset}-"} if offset else {}
            try:
                response = urlopen(Request(MODEL_URL, headers=headers), timeout=30.0)
            except HTTPError as exc:
                # The transfer may have completed just before the process stopped.
                # Recover that complete partial instead of trying to resume past EOF.
                range_header=exc.headers.get("Content-Range", "")
                try: expected=int(range_header.rsplit("/",1)[1]) if "/" in range_header else -1
                except ValueError: expected=-1
                if exc.code==416 and offset>1_000_000 and offset==expected:
                    temporary.replace(path)
                    return path
                raise
            status = int(getattr(response, "status", 200))
            # If the storage server ignored Range, restart that transfer cleanly.
            if offset and status != 206:
                response.close()
                offset = 0
                response = urlopen(MODEL_URL, timeout=30.0)
                status = int(getattr(response, "status", 200))
            content_range = response.headers.get("Content-Range", "")
            content_length = response.headers.get("Content-Length")
            total_size = None
            if "/" in content_range:
                try:
                    total_size = int(content_range.rsplit("/", 1)[1])
                except ValueError:
                    total_size = None
            elif content_length:
                try:
                    total_size = offset + int(content_length)
                except ValueError:
                    total_size = None
            mode = "ab" if offset and status == 206 else "wb"
            with response, temporary.open(mode) as out:
                while True:
                    if cancel_event is not None and cancel_event.is_set():
                        raise InterruptedError("model download cancelled")
                    if time.monotonic() - started > timeout:
                        raise TimeoutError("model download exceeded the 12-hour safety limit")
                    # Small reads work better on slow links; the partial file is
                    # flushed regularly so cancelling does not throw away progress.
                    block = response.read(8192)
                    if not block:
                        break
                    out.write(block)
                    out.flush()
            downloaded = temporary.stat().st_size
            if downloaded < 1_000_000 or (total_size is not None and downloaded != total_size):
                raise RuntimeError(f"incomplete transfer ({downloaded} of {total_size or 'unknown'} bytes)")
            temporary.replace(path)
        except Exception as exc:
            # Keep the partial file. A subsequent click on Enable camera resumes
            # from its current byte count instead of downloading again.
            if isinstance(exc, InterruptedError):
                raise RuntimeError(f"Hand model download cancelled; partial data kept at {temporary}") from exc
            raise RuntimeError(
                "Could not finish the official MediaPipe model download. Any partial file was kept; "
                "retry Enable camera to resume, or copy a valid hand_landmarker.task to "
                + str(path) + f". Details: {exc}"
            ) from exc
        return path

    def initialize(self) -> None:
        if self._landmarker is not None:
            return
        try:
            import mediapipe as mp
            from mediapipe.tasks import python
            from mediapipe.tasks.python import vision
        except Exception as exc:
            raise RuntimeError("MediaPipe Tasks is not installed. Install requirements.txt (Python 3.11/3.12 recommended).") from exc
        model_path = self.ensure_model(self.settings.resolved_model_path(), cancel_event=self.cancel_event)
        options = vision.HandLandmarkerOptions(
            base_options=python.BaseOptions(model_asset_path=str(model_path)),
            running_mode=vision.RunningMode.VIDEO,
            num_hands=2,
            min_hand_detection_confidence=0.52,
            min_hand_presence_confidence=0.50,
            min_tracking_confidence=0.50,
        )
        self._landmarker = vision.HandLandmarker.create_from_options(options)
        self._mp = mp

    def process(self, bgr_frame: np.ndarray, timestamp: float | None = None) -> list[HandState]:
        self.initialize()
        now = float(timestamp if timestamp is not None else time.monotonic())
        timestamp_ms = max(self._last_timestamp_ms + 1, int(now * 1000))
        self._last_timestamp_ms = timestamp_ms
        rgb = np.ascontiguousarray(bgr_frame[:, :, ::-1])
        image = self._mp.Image(image_format=self._mp.ImageFormat.SRGB, data=rgb)
        result = self._landmarker.detect_for_video(image, timestamp_ms)
        raw: list[tuple[str, float, np.ndarray]] = []
        for i, landmarks in enumerate(result.hand_landmarks or []):
            category = "Unknown"
            score = 0.0
            try:
                candidates = result.handedness[i]
                if candidates:
                    category = str(candidates[0].category_name or "Unknown")
                    score = float(candidates[0].score)
            except (IndexError, AttributeError, TypeError):
                pass
            points = np.array([[p.x, p.y, p.z] for p in landmarks], dtype=np.float32)
            raw.append((category, score, points))

        assigned: set[int] = set()
        output: list[HandState] = []
        # Nearest-centroid matching with a handedness preference keeps IDs
        # stable when two hands move; stale tracks expire below.
        for label, confidence, points in raw:
            center_arr = np.mean(points[[0, 5, 9, 13, 17], :2], axis=0)
            center = (float(center_arr[0]), float(center_arr[1]))
            choices = []
            for track_id, track in self._tracks.items():
                if track_id in assigned:
                    continue
                dist = float(np.linalg.norm(np.asarray(track.center) - center))
                if dist < 0.28:
                    label_penalty = 0.0 if track.handedness.lower() == label.lower() else 0.08
                    choices.append((dist + label_penalty, track_id))
            if choices:
                track_id = min(choices)[1]
                track = self._tracks[track_id]
            else:
                track_id = self._next_id
                self._next_id += 1
                responsiveness=max(0.25,min(2.5,self.settings.tracking_sensitivity))
                track = _Track(track_id, label, now, center,
                               LandmarkSmoother(21, self.settings.smoothing_min_cutoff,
                                                self.settings.smoothing_beta*responsiveness))
                self._tracks[track_id] = track
            assigned.add(track_id)
            dt = max(1 / 120, min(0.25, now - track.last_seen))
            smoothed = track.smoother.filter(points, now)
            state = make_hand_state(track_id, label, confidence, smoothed,
                                    self.settings.pinch_enter_ratio,
                                    self.settings.pinch_exit_ratio,
                                    track.pinches, track.center, dt)
            track.handedness, track.last_seen = label, now
            track.center, track.pinches, track.state = state.center, (
                state.pinch_index, state.pinch_middle, state.pinch_ring
            ), state
            output.append(state)

        for track_id in list(self._tracks):
            if now - self._tracks[track_id].last_seen > 0.75:
                del self._tracks[track_id]
        return sorted(output, key=lambda hand: hand.track_id)

    def close(self) -> None:
        if self._landmarker is not None:
            try:
                self._landmarker.close()
            finally:
                self._landmarker = None
        self._tracks.clear()
