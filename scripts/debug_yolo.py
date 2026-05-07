"""Debug YOLO model on a live camera feed."""

import os
import sys

import cv2
from ultralytics import YOLO

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.camera_utils import open_camera


MODEL_PATH = os.path.join("models", "cards.pt")
CAMERA_INDEX = "auto"
CONFIDENCE = 0.6

if not os.path.exists(MODEL_PATH):
    print(f"Model ikke fundet: {MODEL_PATH}")
    exit(1)

print(f"Loading model: {MODEL_PATH}")
model = YOLO(MODEL_PATH)

print(f"Opening camera index {CAMERA_INDEX}")
camera_info = open_camera(CAMERA_INDEX)
cap = camera_info.cap

print(f"Kamera abnet paa index {camera_info.index} via {camera_info.backend_name}")
print()
print("Instruktioner:")
print("  - Hold kort foran kameraet")
print("  - Tryk 'q' for at afslutte")
print()

frame_count = 0
while True:
    ret, frame = cap.read()
    if not ret:
        print("Kunne ikke laese frame")
        break

    frame_count += 1

    results = model(frame, verbose=False)[0]
    boxes = results.boxes

    if frame_count % 5 == 0:
        if len(boxes) == 0:
            print(f"Frame {frame_count}: Ingen kort detekteret")
        else:
            print(f"\nFrame {frame_count}: Detekteret {len(boxes)} kort(e)")
            for i, box in enumerate(boxes):
                label_id = int(box.cls[0])
                label = results.names[label_id]
                confidence = float(box.conf[0])
                print(f"  [{i + 1}] {label} (confidence: {confidence:.2f})")

    for box in boxes:
        if float(box.conf[0]) >= CONFIDENCE:
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            label_id = int(box.cls[0])
            label = results.names[label_id]
            confidence = float(box.conf[0])

            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
            text = f"{label} {confidence:.2f}"
            cv2.putText(frame, text, (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

    cv2.imshow("YOLO Card Detection", frame)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()
print("\nAfsluttet")
