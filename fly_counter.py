import cv2
import numpy as np
import time
from datetime import datetime
import json
import os
import re
import logging

class FlyCounter:
    def __init__(self, camera_source=0):
        """
        Simple fly counter - just counts total flies detected
        camera_source: 0 for webcam, or URL for mobile camera
        """
        # Configure logging
        logging.basicConfig(level=logging.ERROR,
                          format='%(asctime)s - %(levelname)s - %(message)s')

        self.cap = None
        try:
            self.cap = cv2.VideoCapture(camera_source)
            if not self.cap.isOpened():
                raise RuntimeError(f"Could not connect to camera")
        except Exception as e:
            logging.error(f"Camera initialization failed: {str(e)}")
            if self.cap:
                self.cap.release()
            raise RuntimeError("Camera initialization failed. Please check camera connection.")

        # Set resolution
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

        # Detection parameters - EXTREMELY restrictive for flies only
        self.bg_subtractor = cv2.createBackgroundSubtractorMOG2(
            detectShadows=False,  # Disable shadow detection
            varThreshold=50,      # Higher threshold = less sensitive
            history=500           # Longer history = more stable background
        )
        self.min_fly_area = 4       # Minimum 4 pixels
        self.max_fly_area = 12      # MUCH smaller - only tiny objects
        self.frame_count = 0        # Track frames for stability
        self.min_frames_stable = 100 # Wait for background to stabilize

        # Counters
        self.total_detections = 0
        self.session_start = time.time()
        self.detection_log = []

        print("Fly Counter initialized")
        print(f"Camera resolution: {int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))}x{int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))}")

    def __del__(self):
        """Cleanup camera resources"""
        if hasattr(self, 'cap') and self.cap:
            self.cap.release()

    def sanitize_filename(self, filename):
        """Sanitize filename to prevent path traversal attacks"""
        # Remove path traversal attempts
        filename = os.path.basename(filename)
        # Allow only alphanumeric, dots, underscores, and hyphens
        filename = re.sub(r'[^a-zA-Z0-9._-]', '', filename)
        # Ensure it has a proper extension
        if not filename.endswith('.json'):
            filename = filename + '.json'
        # Restrict to current directory
        return os.path.join(os.getcwd(), filename)

    def validate_ip_segment(self, ip_segment):
        """Validate IP address segment for mobile camera"""
        try:
            num = int(ip_segment)
            if 1 <= num <= 254:  # Valid IP range
                return num
            else:
                raise ValueError("IP segment must be between 1-254")
        except (ValueError, TypeError):
            raise ValueError("Invalid IP segment format")

    def detect_flies(self, frame):
        """Detect fly-like objects - EXTREMELY restrictive to avoid hair/clothing detection"""
        self.frame_count += 1

        # Don't detect anything until background is stable
        if self.frame_count < self.min_frames_stable:
            return 0, []

        # Convert to grayscale
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        # Heavy blur to eliminate hair and texture details
        blurred = cv2.GaussianBlur(gray, (11, 11), 0)

        # Apply background subtraction
        fg_mask = self.bg_subtractor.apply(blurred)

        # VERY aggressive noise reduction to eliminate hair detection
        # Large kernel to remove fine details like hair
        kernel_large = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_OPEN, kernel_large)

        # Close small gaps
        kernel_small = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_CLOSE, kernel_small)

        # Multiple median blur passes to remove noise
        fg_mask = cv2.medianBlur(fg_mask, 5)
        fg_mask = cv2.medianBlur(fg_mask, 3)

        # Additional erosion to make detection even stricter
        fg_mask = cv2.erode(fg_mask, kernel_small, iterations=1)

        # Find contours
        contours, _ = cv2.findContours(fg_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        fly_count = 0
        fly_positions = []

        for contour in contours:
            area = cv2.contourArea(contour)

            # EXTREMELY strict size filter - only very tiny objects
            if self.min_fly_area <= area <= self.max_fly_area:
                x, y, w, h = cv2.boundingRect(contour)

                # Very strict size limits - must be tiny in both dimensions
                if w <= 8 and h <= 8:  # Maximum 8x8 pixels

                    # Very strict aspect ratio - must be nearly square/circular
                    aspect_ratio = w / h if h > 0 else 1
                    if 0.7 <= aspect_ratio <= 1.4:  # Very circular requirement

                        # Check that the object is isolated (not part of larger movement)
                        # Expand region to check surroundings
                        expand = 20
                        x_start = max(0, x - expand)
                        y_start = max(0, y - expand)
                        x_end = min(fg_mask.shape[1], x + w + expand)
                        y_end = min(fg_mask.shape[0], y + h + expand)

                        surrounding_roi = fg_mask[y_start:y_end, x_start:x_end]

                        if surrounding_roi.size > 0:
                            # Check if object is isolated (little surrounding movement)
                            surrounding_pixels = np.sum(surrounding_roi)
                            object_pixels = np.sum(fg_mask[y:y+h, x:x+w])

                            # Object should be most of the movement in the area
                            if surrounding_pixels > 0:
                                isolation_ratio = object_pixels / surrounding_pixels

                                # Must be an isolated object (not part of larger movement like hair)
                                if isolation_ratio > 0.4:  # Object is >40% of movement in area
                                    fly_count += 1
                                    center_x = x + w // 2
                                    center_y = y + h // 2
                                    fly_positions.append({
                                        'center': (center_x, center_y),
                                        'bbox': (x, y, w, h),
                                        'area': area,
                                        'isolation': isolation_ratio
                                    })

        return fly_count, fly_positions

    def draw_detections(self, frame, flies):
        """Draw detected flies on frame"""
        for fly in flies:
            center = fly['center']
            bbox = fly['bbox']

            # Draw bounding box
            x, y, w, h = bbox
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)

            # Draw center point
            cv2.circle(frame, center, 3, (0, 0, 255), -1)

    def display_stats(self, frame, current_count):
        """Display counting statistics on frame"""
        # Background for text
        cv2.rectangle(frame, (10, 10), (400, 160), (0, 0, 0), -1)
        cv2.rectangle(frame, (10, 10), (400, 160), (255, 255, 255), 2)

        # Statistics text
        runtime = time.time() - self.session_start
        runtime_str = f"{int(runtime//3600)}h {int((runtime%3600)//60)}m {int(runtime%60)}s"

        # Show stabilization status
        stabilizing = self.frame_count < self.min_frames_stable
        stability_status = "STABILIZING..." if stabilizing else "READY"

        stats = [
            f"Status: {stability_status}",
            f"Current flies: {current_count}",
            f"Total detections: {self.total_detections}",
            f"Runtime: {runtime_str}",
            f"Rate: {self.total_detections/max(runtime/60, 0.1):.1f} flies/min",
            f"Max size: {self.max_fly_area} pixels (ULTRA-STRICT)"
        ]

        for i, stat in enumerate(stats):
            y_pos = 25 + (i * 20)
            cv2.putText(frame, stat, (15, y_pos),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

    def save_data(self, filename="fly_count_data.json"):
        """Save counting data with secure file handling"""
        try:
            # Sanitize filename to prevent path traversal
            safe_filename = self.sanitize_filename(filename)

            runtime = time.time() - self.session_start

            data = {
                'session_info': {
                    'start_time': datetime.fromtimestamp(self.session_start).isoformat(),
                    'end_time': datetime.now().isoformat(),
                    'duration_seconds': runtime,
                    'duration_formatted': f"{int(runtime//3600)}h {int((runtime%3600)//60)}m {int(runtime%60)}s"
                },
                'statistics': {
                    'total_detections': self.total_detections,
                    'average_per_minute': self.total_detections / max(runtime/60, 0.1),
                    'average_per_hour': self.total_detections / max(runtime/3600, 0.1)
                },
                'detection_log': self.detection_log
            }

            with open(safe_filename, 'w') as f:
                json.dump(data, f, indent=2)

            print(f"Data saved to {safe_filename}")

        except Exception as e:
            logging.error(f"Failed to save data: {str(e)}")
            print("Error: Failed to save data. Check permissions and disk space.")

    def print_summary(self):
        """Print final summary"""
        runtime = time.time() - self.session_start
        print("\n" + "="*50)
        print("FLY COUNTING SESSION SUMMARY")
        print("="*50)
        print(f"Total flies detected: {self.total_detections}")
        print(f"Session duration: {int(runtime//3600)}h {int((runtime%3600)//60)}m {int(runtime%60)}s")
        print(f"Average rate: {self.total_detections/max(runtime/60, 0.1):.1f} flies per minute")
        print(f"Average rate: {self.total_detections/max(runtime/3600, 0.1):.1f} flies per hour")
        print("="*50)

    def run(self):
        """Main counting loop"""
        print("Starting Fly Counter...")
        print("Controls:")
        print("  - Press 'q' to quit")
        print("  - Press 's' to save data")
        print("  - Press 'r' to reset counter")
        print("  - ESC to exit")

        while True:
            ret, frame = self.cap.read()
            if not ret:
                print("Failed to read from camera")
                break

            # Detect flies
            current_count, fly_positions = self.detect_flies(frame)

            # Update total count
            self.total_detections += current_count

            # Log detections with timestamp
            if current_count > 0:
                self.detection_log.append({
                    'timestamp': datetime.now().isoformat(),
                    'count': current_count,
                    'positions': [f['center'] for f in fly_positions]
                })

            # Draw detections
            self.draw_detections(frame, fly_positions)

            # Display statistics
            self.display_stats(frame, current_count)

            # Show instructions
            cv2.putText(frame, "Press 'q'=quit, 's'=save, 'r'=reset, '+'/'-'=adjust sensitivity",
                       (10, frame.shape[0] - 40),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 2)
            cv2.putText(frame, "ULTRA-STRICT MODE: Stay COMPLETELY out of view! Wait for READY status.",
                       (10, frame.shape[0] - 20),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 100, 100), 2)

            cv2.imshow("Fly Counter", frame)

            key = cv2.waitKey(1) & 0xFF
            if key == ord('q') or key == 27:  # 'q' or ESC
                break
            elif key == ord('s'):
                self.save_data()
            elif key == ord('r'):
                self.total_detections = 0
                self.detection_log = []
                self.session_start = time.time()
                print("Counter reset!")
            elif key == ord('+') or key == ord('='):
                self.max_fly_area = min(50, self.max_fly_area + 2)
                print(f"Increased sensitivity: max area = {self.max_fly_area}")
            elif key == ord('-'):
                self.max_fly_area = max(5, self.max_fly_area - 2)
                print(f"Decreased sensitivity: max area = {self.max_fly_area}")

        self.cap.release()
        cv2.destroyAllWindows()

        # Save final data and show summary
        self.save_data()
        self.print_summary()

def main():
    """Main function with camera selection"""
    print("Fly Counter - Select Camera Source")
    print("="*40)
    print("1. Webcam (USB camera)")
    print("2. Mobile phone (IP Webcam)")
    print("3. Exit")

    choice = input("Enter choice (1-3): ").strip()

    if choice == '1':
        counter = FlyCounter(0)  # Webcam
    elif choice == '2':
        print("Enter just the last number of your phone's IP address")
        print("(Your phone shows something like: http://192.168.1.XXX:8080)")

        try:
            ip_input = input("Enter the last number (1-254): ").strip()

            # Create temporary counter instance to use validation method
            temp_counter = FlyCounter.__new__(FlyCounter)
            ip_last = temp_counter.validate_ip_segment(ip_input)

            # Build the full URL
            url = f"http://192.168.1.{ip_last}:8080/video"
            print(f"Using URL: {url}")
            counter = FlyCounter(url)  # Mobile camera

        except ValueError as e:
            print(f"Error: {e}")
            return
        except Exception as e:
            print("Error: Failed to connect to mobile camera. Check IP address and network connection.")
            return
    elif choice == '3':
        print("Goodbye!")
        return
    else:
        print("Invalid choice")
        return

    counter.run()

if __name__ == "__main__":
    main()