"""Card reader implementations."""

import os
import random
import threading
from abc import ABC, abstractmethod

from .camera_utils import open_camera
from .constants import CAPTURE_WAIT, CONFIDENCE, RANKS, SUIT_MAP, SUITS

try:
    import cv2
except ImportError:
    cv2 = None


class CardReader(ABC):
    """Abstract base class for card readers."""

    @abstractmethod
    def read_cards(self, n=2) -> list:
        pass

    def read_one_card(self) -> tuple:
        return self.read_cards(1)[0]

    def release(self):
        pass


class SimulatedCardReader(CardReader):
    """Simulated card reader - random cards."""

    def __init__(self):
        self._deck = self._new_deck()

    def _new_deck(self):
        d = [(r, s) for s in SUITS for r in RANKS]
        random.shuffle(d)
        return d

    def read_cards(self, n=2):
        if len(self._deck) < n:
            self._deck = self._new_deck()
        cards = self._deck[:n]
        self._deck = self._deck[n:]
        return cards


class YOLOCardReader(CardReader):
    """YOLO-based card reader from camera."""

    _RANK_ALIASES = {
        "T": "10",
        "TEN": "10",
        "ACE": "A",
        "1": "A",
    }

    def __init__(self, model_path, camera_index="auto", camera_info=None):
        try:
            from ultralytics import YOLO
        except ImportError as e:
            raise ImportError("ultralytics er ikke installeret. Kor: pip install ultralytics") from e

        if cv2 is None:
            raise ImportError("OpenCV (cv2) er ikke installeret. Kor: pip install opencv-python")

        if not os.path.exists(model_path):
            raise FileNotFoundError(f"Model fil ikke fundet: {model_path}")

        self._cap = None
        self._running = False

        try:
            self._cv2 = cv2
            self._model = YOLO(model_path)
            self._model_path = model_path

            if camera_info is None:
                print(f"[YOLO] Scanner efter kamera (foretrukket index: {camera_index})...")
                camera_info = open_camera(camera_index)

            self._cap = camera_info.cap
            self._camera_index = camera_info.index
            self._camera_backend = camera_info.backend_name
            print(f"[YOLO] Kamera klar: index {self._camera_index} via {self._camera_backend}")

            self._last_frame = None
            self._frame_lock = threading.Lock()
            self._running = True
            self._thread = threading.Thread(target=self._capture_loop, daemon=True)
            self._thread.start()

            self._last_detections = []

            model_names = self._model.names
            if isinstance(model_names, dict):
                model_names = list(model_names.values())
            print(f"[YOLO] Model loaded: {model_path}")
            print(f"[YOLO] Model classes: {model_names}")
            print(f"[YOLO] Camera opened: index {self._camera_index}")

        except Exception:
            self.release()
            raise

    def _capture_loop(self):
        while self._running:
            ret, frame = self._cap.read()
            if ret:
                with self._frame_lock:
                    self._last_frame = frame
            else:
                import time

                time.sleep(0.05)

    def get_frame(self):
        with self._frame_lock:
            return self._last_frame.copy() if self._last_frame is not None else None

    def _parse_label(self, label, fallback_suit):
        label = str(label).strip().replace("-", "_").replace(" ", "_")
        parts = [part for part in label.split("_") if part]

        rank = parts[0].upper() if parts else ""
        rank = self._RANK_ALIASES.get(rank, rank)

        suit = fallback_suit
        if len(parts) >= 2:
            suit = SUIT_MAP.get(parts[1].lower(), fallback_suit)

        if rank not in RANKS:
            print(f"[YOLO] Ignorerer ukendt model-label: {label}")
            return None
        return (rank, suit)

    def _detect_all_cards(self):
        """Detect all cards in the frame and sort them left to right."""
        import time

        time.sleep(CAPTURE_WAIT)
        frame = self.get_frame()
        detected = []

        if frame is not None:
            results = self._model(frame, verbose=False)[0]
            boxes = results.boxes

            boxes_sorted = sorted(boxes, key=lambda b: float(b.xywh[0][0]))

            for position, box in enumerate(boxes_sorted):
                if float(box.conf[0]) < CONFIDENCE:
                    continue
                label = results.names[int(box.cls[0])]
                suit = SUITS[position % len(SUITS)]

                card = self._parse_label(label, suit)
                if card:
                    detected.append(card)

            self._last_detections = detected
            if detected:
                print(f"[YOLO] Detekteret: {', '.join(rank for rank, _ in detected)}")
            else:
                print("[YOLO] Ingen kort over confidence threshold.")

        return detected

    def reset_round(self):
        self._last_detections = []

    def read_player_hand(self, n=2):
        """Read the player's visible hand from left to right."""
        cards = self._detect_all_cards()
        if len(cards) < n:
            raise RuntimeError(
                f"YOLO fandt kun {len(cards)}/{n} spillerkort. "
                "Laeg spillerens kort tydeligt i kamerazonen og prov igen."
            )
        return cards[:n]

    def read_next_player_card(self, current_hand_size):
        """Read the next physical player card without simulating a fallback."""
        cards = self._detect_all_cards()
        if len(cards) > current_hand_size:
            return cards[current_hand_size]
        if current_hand_size > 0 and len(cards) == 1:
            return cards[0]

        raise RuntimeError(
            "YOLO fandt ikke et nyt spillerkort. "
            "Vis enten hele spillerhaanden med det nye kort til hojre, "
            "eller vis kun det nye kort og prov igen."
        )

    def read_cards(self, n=2):
        """Read visible player cards. YOLO mode never simulates missing cards."""
        return self.read_player_hand(n)

    def read_one_card(self) -> tuple:
        """Read one visible player card. Prefer read_next_player_card in game flow."""
        return self.read_player_hand(1)[0]

    def release(self):
        self._running = False
        if hasattr(self, "_thread") and self._thread.is_alive():
            self._thread.join(timeout=1.0)
        if self._cap is not None:
            self._cap.release()
            self._cap = None
