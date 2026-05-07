"""Casino Vision Trainer - Blackjack GUI entry point."""

import os
import tkinter as tk

from src.camera_utils import open_camera
from src.card_readers import YOLOCardReader
from src.constants import CAMERA_INDEX, MODEL_PATH
from src.game import BlackjackGame
from src.gui import BlackjackGUI


def _check_camera_available(camera_index):
    """Find a usable camera and return CameraInfo, or None if nothing works."""
    try:
        return open_camera(camera_index)
    except Exception as e:
        print(f"[ERROR] Kamera scan fejlede: {e}")
        return None


def main():
    camera_info = _check_camera_available(CAMERA_INDEX)
    has_model = os.path.exists(MODEL_PATH)

    if camera_info is None:
        print(f"[ERROR] Intet brugbart kamera fundet (CAMERA_INDEX={CAMERA_INDEX}).")
        print("[ERROR] Tilslut USB-webcam, luk andre kamera-apps, eller kor: python scan_camera.py")
        return

    if not has_model:
        print(f"[ERROR] Ingen model fundet: {MODEL_PATH}")
        print("[ERROR] Traen en model forst eller placer den i models/cards.pt")
        camera_info.cap.release()
        return

    reader = None
    try:
        print(f"[START] Kamera fundet paa index {camera_info.index} ({camera_info.backend_name})")
        print(f"[START] Model fundet: {MODEL_PATH}")
        print("[START] Initialiserer YOLO-kortlaeser...")
        reader = YOLOCardReader(MODEL_PATH, CAMERA_INDEX, camera_info=camera_info)
        print("[START] YOLO aktiveret.")
    except TimeoutError as e:
        print(f"[ERROR] Timeout ved kameraaabning: {e}")
        camera_info.cap.release()
        return
    except (RuntimeError, FileNotFoundError, ImportError) as e:
        print(f"[ERROR] {e}")
        camera_info.cap.release()
        return
    except KeyboardInterrupt:
        print("[ERROR] Initialisering afbrudt.")
        camera_info.cap.release()
        return
    except Exception as e:
        print(f"[ERROR] Uventet fejl: {e}")
        camera_info.cap.release()
        return

    try:
        game = BlackjackGame(reader)
        root = tk.Tk()
        root.geometry("1220x760")
        root.minsize(1080, 680)
        BlackjackGUI(root, game, yolo_mode=True)
        root.mainloop()
    except KeyboardInterrupt:
        print("\n[STOP] Spillet stoppet af bruger.")
        if reader:
            reader.release()
    except Exception as e:
        print(f"[ERROR] Spil-fejl: {e}")
        if reader:
            reader.release()
        raise


if __name__ == "__main__":
    main()
