#!/usr/bin/env python
"""Scan for available cameras."""

from src.camera_utils import scan_available_cameras


print("Scanning for available cameras...")
print()

found = scan_available_cameras()

if not found:
    print("No cameras detected")
else:
    for index, backend_name, shape in found:
        height, width = shape[:2]
        print(f"Camera found at index {index} via {backend_name} ({width}x{height})")
    print()
    print('You can keep CAMERA_INDEX = "auto", or set it to one of the indices above.')
