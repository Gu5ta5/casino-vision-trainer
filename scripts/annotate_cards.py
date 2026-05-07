#!/usr/bin/env python3
"""
Interactive Card Annotation Tool
Annotate playing cards with bounding boxes using mouse drawing
Saves in YOLO format (class_id center_x center_y width height)
"""

import cv2
import os
import json
from pathlib import Path
import numpy as np
from dataclasses import dataclass

@dataclass
class Box:
    x1: int
    y1: int
    x2: int
    y2: int
    
    def is_valid(self):
        return self.x1 != self.x2 and self.y1 != self.y2

# Blackjack card values (suits don't matter)
CARD_CLASSES = {
    0: "2",
    1: "3",
    2: "4",
    3: "5",
    4: "6",
    5: "7",
    6: "8",
    7: "9",
    8: "10",
    9: "A"  # Ace (counts as 1 or 11)
}

class CardAnnotator:
    def __init__(self, image_dir, label_dir):
        self.image_dir = Path(image_dir)
        self.label_dir = Path(label_dir)
        self.label_dir.mkdir(parents=True, exist_ok=True)
        
        # Get all image files
        self.image_files = sorted([
            f for f in self.image_dir.glob("*") 
            if f.suffix.lower() in ['.jpg', '.jpeg', '.png', '.bmp']
        ])
        
        self.current_idx = 0
        self.current_image = None
        self.original_image = None
        self.boxes = []
        self.current_box = None
        self.selected_class = None
        self.drawing = False
        
    def get_class_id(self, class_name):
        """Get class ID from class name"""
        for cid, cname in CARD_CLASSES.items():
            if cname == class_name:
                return cid
        return None
    
    def mouse_callback(self, event, x, y, flags, param):
        if event == cv2.EVENT_LBUTTONDOWN:
            self.drawing = True
            self.current_box = Box(x, y, x, y)
            
        elif event == cv2.EVENT_MOUSEMOVE:
            if self.drawing and self.current_box:
                self.current_box.x2 = x
                self.current_box.y2 = y
                self.display_image()
                
        elif event == cv2.EVENT_LBUTTONUP:
            self.drawing = False
            if self.current_box and self.current_box.is_valid():
                self.boxes.append((self.current_box, self.selected_class))
                self.current_box = None
                self.display_image()
    
    def display_image(self):
        """Display current image with boxes"""
        img = self.original_image.copy()
        
        # Draw completed boxes
        for box, class_name in self.boxes:
            cv2.rectangle(img, (box.x1, box.y1), (box.x2, box.y2), (0, 255, 0), 2)
            label = f"{class_name} [{self.get_class_id(class_name)}]"
            cv2.putText(img, label, (box.x1, box.y1 - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
        
        # Draw current box being drawn
        if self.current_box:
            cv2.rectangle(img, (self.current_box.x1, self.current_box.y1), 
                         (self.current_box.x2, self.current_box.y2), (0, 165, 255), 2)
        
        # Add info text
        h, w = img.shape[:2]
        info_text = f"Image {self.current_idx + 1}/{len(self.image_files)}"
        cv2.putText(img, info_text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        class_text = f"Class: {self.selected_class if self.selected_class else 'NONE'}"
        cv2.putText(img, class_text, (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
        
        boxes_text = f"Boxes: {len(self.boxes)}"
        cv2.putText(img, boxes_text, (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 0), 2)
        
        self.current_image = img
        cv2.imshow("Card Annotator", img)
    
    def show_class_menu(self):
        """Display menu to select card value"""
        print("\n" + "="*60)
        print("SELECT CARD VALUE (Blackjack):")
        print("="*60)
        
        for cid, card_name in CARD_CLASSES.items():
            print(f"  {cid}: {card_name}")
        
        print("\nEnter class ID (0-9) or 'q' to skip: ", end="")
    
    def select_class(self):
        """Interactively select a card value"""
        while True:
            self.show_class_menu()
            try:
                user_input = input().strip()
                if user_input.lower() == 'q':
                    return None
                cid = int(user_input)
                if 0 <= cid <= 9:
                    self.selected_class = CARD_CLASSES[cid]
                    print(f"✓ Selected: {self.selected_class}")
                    return cid
                else:
                    print("✗ Invalid class ID. Please enter 0-9")
            except ValueError:
                print("✗ Invalid input. Please enter a number or 'q'")
    
    def process_image(self):
        """Process current image"""
        if self.current_idx >= len(self.image_files):
            return False
        
        image_path = self.image_files[self.current_idx]
        self.original_image = cv2.imread(str(image_path))
        
        if self.original_image is None:
            print(f"✗ Could not load image: {image_path}")
            return True
        
        # Resize if too large
        h, w = self.original_image.shape[:2]
        if w > 1280 or h > 960:
            scale = min(1280/w, 960/h)
            new_w, new_h = int(w * scale), int(h * scale)
            self.original_image = cv2.resize(self.original_image, (new_w, new_h))
        
        self.boxes = []
        self.current_box = None
        self.selected_class = None
        
        print(f"\n{'='*60}")
        print(f"Image {self.current_idx + 1}/{len(self.image_files)}: {image_path.name}")
        print(f"{'='*60}")
        
        cv2.namedWindow("Card Annotator")
        cv2.setMouseCallback("Card Annotator", self.mouse_callback)
        
        self.display_image()
        
        while True:
            key = cv2.waitKey(0) & 0xFF
            
            if key == ord('c'):  # Select class
                self.select_class()
                if self.selected_class:
                    print(f"Ready to draw box for: {self.selected_class}")
                    print("Draw by clicking and dragging")
                    self.display_image()
            
            elif key == ord('u'):  # Undo last box
                if self.boxes:
                    removed = self.boxes.pop()
                    print(f"✓ Removed box: {removed[1]}")
                    self.display_image()
                else:
                    print("✗ No boxes to undo")
            
            elif key == ord('s'):  # Save annotations
                self.save_annotations()
                break
            
            elif key == ord('n'):  # Next image
                print("⊘ Skipped (no annotations saved)")
                break
            
            elif key == ord('q'):  # Quit
                cv2.destroyAllWindows()
                print("\nExiting...")
                return False
            
            elif key == ord('h'):  # Help
                self.show_help()
                self.display_image()
            
            else:
                print(f"Unknown key. Press 'h' for help")
        
        cv2.destroyAllWindows()
        return True
    
    def show_help(self):
        """Display help menu"""
        print("\n" + "="*60)
        print("KEYBOARD SHORTCUTS:")
        print("="*60)
        print("  c    - Select card class")
        print("  Draw - Click and drag to draw box")
        print("  u    - Undo last box")
        print("  s    - Save and go to next image")
        print("  n    - Skip to next image (no save)")
        print("  h    - Show this help")
        print("  q    - Quit")
        print("="*60)
    
    def save_annotations(self):
        """Save boxes in YOLO format"""
        if not self.boxes:
            print("⊘ No boxes to save")
            return
        
        image_path = self.image_files[self.current_idx]
        label_path = self.label_dir / f"{image_path.stem}.txt"
        
        h, w = self.original_image.shape[:2]
        
        with open(label_path, 'w') as f:
            for box, class_name in self.boxes:
                class_id = self.get_class_id(class_name)
                
                # Normalize coordinates to 0-1
                center_x = (box.x1 + box.x2) / 2 / w
                center_y = (box.y1 + box.y2) / 2 / h
                box_width = abs(box.x2 - box.x1) / w
                box_height = abs(box.y2 - box.y1) / h
                
                f.write(f"{class_id} {center_x:.6f} {center_y:.6f} {box_width:.6f} {box_height:.6f}\n")
        
        print(f"✓ Saved {len(self.boxes)} annotations to: {label_path}")
    
    def run(self):
        """Main loop"""
        print("\n" + "="*60)
        print("CARD ANNOTATION TOOL")
        print("="*60)
        print(f"Found {len(self.image_files)} images")
        print("Press 'h' during annotation for help")
        print("="*60)
        
        if not self.image_files:
            print("✗ No images found!")
            return
        
        self.show_help()
        
        while self.current_idx < len(self.image_files):
            if not self.process_image():
                break
            self.current_idx += 1
        
        print(f"\n✓ Annotation complete!")
        print(f"Labels saved to: {self.label_dir}")


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Annotate playing card images")
    parser.add_argument("--images", default=None,
                       help="Path to images directory")
    parser.add_argument("--labels", default=None,
                       help="Path to labels directory")
    
    args = parser.parse_args()
    
    # If no paths provided, ask user to choose
    if args.images is None or args.labels is None:
        print("\n" + "="*60)
        print("VÆLG MAPPE AT ANNOTERE:")
        print("="*60)
        print("1. train (træningsdata)")
        print("2. val (validering)")
        print("3. test (test)")
        print("="*60)
        
        choice = input("Vælg (1/2/3): ").strip()
        
        folder_map = {
            "1": "train",
            "2": "val",
            "3": "test"
        }
        
        if choice not in folder_map:
            print("✗ Ugyldigt valg!")
            return
        
        folder = folder_map[choice]
        args.images = f"datasets/cards/images/{folder}"
        args.labels = f"datasets/cards/labels/{folder}"
        print(f"✓ Valgt: {folder}\n")
    
    # Check if paths exist
    if not os.path.exists(args.images):
        print(f"✗ Image directory not found: {args.images}")
        return
    
    annotator = CardAnnotator(args.images, args.labels)
    annotator.run()


if __name__ == "__main__":
    main()
