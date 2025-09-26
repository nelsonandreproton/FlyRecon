import cv2
import numpy as np
import time
from datetime import datetime
import json
import os
import re
import logging
import math
from collections import deque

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

        # Fly-specific detection parameters
        self.bg_subtractor = cv2.createBackgroundSubtractorMOG2(
            detectShadows=False,  # Disable shadow detection
            varThreshold=80,      # Higher threshold for less sensitivity to gradual changes
            history=1000          # Longer history for very stable background
        )

        # Fly behavior parameters
        self.frame_count = 0
        self.min_frames_stable = 150  # More stabilization time

        # Fly-specific characteristics (more permissive)
        self.min_fly_speed = 1.0      # Flies can move slowly
        self.max_fly_speed = 150.0    # Allow faster movement
        self.fly_erratic_threshold = 0.2  # Less strict erratic movement requirement
        self.min_darkness_ratio = 0.7     # Flies are darker than background

        # Movement history for behavior analysis
        self.movement_history = {}    # Track movement patterns
        self.behavior_window = 10     # Frames to analyze behavior
        self.debug_mode = False       # Toggle debug info

        # Tracking system
        self.tracks = {}  # Dictionary to store active tracks
        self.next_track_id = 0
        self.max_track_distance = 150  # Increased distance for better tracking
        self.max_track_age = 60  # Longer persistence to avoid losing tracks
        self.track_colors = [
            (0, 255, 0),   # Green
            (255, 0, 0),   # Blue
            (0, 0, 255),   # Red
            (255, 255, 0), # Cyan
            (255, 0, 255), # Magenta
            (0, 255, 255), # Yellow
        ]

        # Counters
        self.unique_fly_count = 0  # Count of unique flies seen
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

    def calculate_distance(self, p1, p2):
        """Calculate Euclidean distance between two points"""
        return math.sqrt((p1[0] - p2[0])**2 + (p1[1] - p2[1])**2)

    def predict_position(self, track):
        """Predict where a track might be based on movement history"""
        if track['track_id'] not in self.movement_history:
            return track['position']

        positions = list(self.movement_history[track['track_id']])
        if len(positions) < 2:
            return track['position']

        # Simple linear prediction based on last movement
        last_pos = positions[-1]
        prev_pos = positions[-2]

        dx = last_pos[0] - prev_pos[0]
        dy = last_pos[1] - prev_pos[1]

        # Predict next position
        predicted_x = last_pos[0] + dx
        predicted_y = last_pos[1] + dy

        return (predicted_x, predicted_y)

    def merge_close_tracks(self):
        """Merge tracks that are too close to each other (likely same fly)"""
        merge_distance = 100  # More aggressive distance threshold for merging tracks
        tracks_to_remove = set()

        track_ids = list(self.tracks.keys())
        for i, track_id1 in enumerate(track_ids):
            if track_id1 in tracks_to_remove:
                continue

            track1 = self.tracks[track_id1]
            pos1 = track1['position']

            for j, track_id2 in enumerate(track_ids[i+1:], start=i+1):
                if track_id2 in tracks_to_remove:
                    continue

                track2 = self.tracks[track_id2]
                pos2 = track2['position']

                distance = self.calculate_distance(pos1, pos2)

                if distance < merge_distance:
                    # Merge tracks - keep the confirmed fly or the older track
                    keep_track = track_id1
                    remove_track = track_id2

                    # Prioritize confirmed flies
                    if track2.get('confirmed_fly', False) and not track1.get('confirmed_fly', False):
                        keep_track = track_id2
                        remove_track = track_id1
                    elif track1.get('confirmed_fly', False) and track2.get('confirmed_fly', False):
                        # Both confirmed - keep the one that was confirmed first
                        if track2.get('first_seen', 0) < track1.get('first_seen', 0):
                            keep_track = track_id2
                            remove_track = track_id1

                    tracks_to_remove.add(remove_track)

                    if self.debug_mode:
                        print(f"Merging tracks {remove_track} into {keep_track} (distance: {distance:.1f})")

        # Remove merged tracks
        for track_id in tracks_to_remove:
            if track_id in self.movement_history:
                del self.movement_history[track_id]
            if track_id in self.tracks:
                del self.tracks[track_id]

    def update_tracks(self, detections):
        """Update fly tracks with improved persistence and prediction"""
        # Age all existing tracks but be more conservative about removal
        for track_id in list(self.tracks.keys()):
            self.tracks[track_id]['age'] += 1

            # Only remove tracks that are VERY old or definitively non-flies
            should_remove = False

            if self.tracks[track_id].get('confirmed_non_fly', False):
                should_remove = True
            elif self.tracks[track_id]['age'] > self.max_track_age:
                # For confirmed flies, be even more conservative
                if not self.tracks[track_id].get('confirmed_fly', False):
                    should_remove = True
                elif self.tracks[track_id]['age'] > self.max_track_age * 3:  # Even more time for flies
                    should_remove = True

            if should_remove:
                if self.debug_mode:
                    print(f"Removing track {track_id} (age: {self.tracks[track_id]['age']}, confirmed: {self.tracks[track_id].get('confirmed_fly', False)})")
                # Clean up movement history
                if track_id in self.movement_history:
                    del self.movement_history[track_id]
                del self.tracks[track_id]

        # Enhanced matching with much larger search radius
        matched_detections = set()
        matched_tracks = set()

        # Sort detections by area (larger first) to prioritize better detections
        detections_with_idx = [(i, detection) for i, detection in enumerate(detections)]
        detections_with_idx.sort(key=lambda x: x[1]['area'], reverse=True)

        # First pass: match detections to existing tracks using both current and predicted positions
        for detection_idx, detection in detections_with_idx:
            if detection_idx in matched_detections:
                continue

            detection_center = detection['center']
            best_track_id = None
            best_distance = float('inf')

            # Find closest track (considering both current and predicted positions)
            for track_id, track in self.tracks.items():
                if track_id in matched_tracks:
                    continue

                # Check distance to current position
                current_distance = self.calculate_distance(detection_center, track['position'])

                # Check distance to predicted position for better tracking
                predicted_pos = self.predict_position({**track, 'track_id': track_id})
                predicted_distance = self.calculate_distance(detection_center, predicted_pos)

                # Use the better of the two distances
                distance = min(current_distance, predicted_distance)

                if distance < self.max_track_distance and distance < best_distance:
                    best_distance = distance
                    best_track_id = track_id

            # Update existing track
            if best_track_id is not None:
                # Update track position
                self.tracks[best_track_id]['position'] = detection_center
                self.tracks[best_track_id]['bbox'] = detection['bbox']
                self.tracks[best_track_id]['age'] = 0  # Reset age since we found the track
                self.tracks[best_track_id]['area'] = detection['area']

                # Continue behavioral analysis only if not yet confirmed
                if not self.tracks[best_track_id].get('confirmed_fly', False):
                    if self.analyze_fly_behavior(detection_center, best_track_id):
                        self.tracks[best_track_id]['confirmed_fly'] = True

                        # Only count as new fly when behavior is confirmed for the FIRST time
                        if not self.tracks[best_track_id].get('counted', False):
                            self.unique_fly_count += 1
                            self.tracks[best_track_id]['counted'] = True

                            if self.debug_mode:
                                print(f"NEW FLY CONFIRMED: Track {best_track_id}, Total unique flies: {self.unique_fly_count}")

                            # Log confirmed fly detection
                            self.detection_log.append({
                                'timestamp': datetime.now().isoformat(),
                                'track_id': best_track_id,
                                'position': detection_center,
                                'event': 'confirmed_fly_detected'
                            })
                else:
                    # Already confirmed as fly, just continue tracking
                    self.analyze_fly_behavior(detection_center, best_track_id)  # Keep updating movement history

                matched_detections.add(detection_idx)
                matched_tracks.add(best_track_id)

        # Second pass: create new tracks only for unmatched detections
        # But be more restrictive about creating new tracks
        for detection_idx, detection in enumerate(detections):
            if detection_idx in matched_detections:
                continue

            # Check if this detection is too close to any existing track
            detection_center = detection['center']
            too_close_to_existing = False

            for track in self.tracks.values():
                distance = self.calculate_distance(detection_center, track['position'])
                if distance < 80:  # More aggressive: Don't create new track if too close to existing
                    too_close_to_existing = True
                    break

            if not too_close_to_existing:
                # Create new track (but don't count it yet)
                track_id = self.next_track_id
                self.next_track_id += 1

                self.tracks[track_id] = {
                    'position': detection['center'],
                    'bbox': detection['bbox'],
                    'age': 0,
                    'area': detection['area'],
                    'first_seen': time.time(),
                    'confirmed_fly': False,
                    'confirmed_non_fly': False,
                    'counted': False
                }

                if self.debug_mode:
                    print(f"Created new track {track_id}")

        # Merge tracks that are too close together
        self.merge_close_tracks()

        # Count only confirmed flies for display
        confirmed_flies = sum(1 for track in self.tracks.values()
                            if track.get('confirmed_fly', False))

        return confirmed_flies

    def analyze_fly_behavior(self, center, track_id):
        """Analyze movement pattern to determine if it's fly-like behavior"""
        if track_id not in self.movement_history:
            self.movement_history[track_id] = deque(maxlen=self.behavior_window)

        # Add current position
        self.movement_history[track_id].append(center)

        # Need at least 3 points to analyze behavior
        if len(self.movement_history[track_id]) < 3:
            return False

        positions = list(self.movement_history[track_id])

        # Calculate speeds between consecutive points
        speeds = []
        directions = []

        for i in range(1, len(positions)):
            dx = positions[i][0] - positions[i-1][0]
            dy = positions[i][1] - positions[i-1][1]
            speed = math.sqrt(dx*dx + dy*dy)
            speeds.append(speed)

            # Calculate direction (angle)
            if speed > 0:
                direction = math.atan2(dy, dx)
                directions.append(direction)

        if not speeds:
            return False

        # Fly characteristics:
        # 1. Speed should be in fly range
        avg_speed = np.mean(speeds)
        if not (self.min_fly_speed <= avg_speed <= self.max_fly_speed):
            return False

        # 2. Flies move erratically (frequent direction changes)
        if len(directions) >= 2:
            direction_changes = 0
            for i in range(1, len(directions)):
                angle_diff = abs(directions[i] - directions[i-1])
                # Normalize angle difference to 0-π
                angle_diff = min(angle_diff, 2*math.pi - angle_diff)
                if angle_diff > math.pi/3:  # Significant direction change (>60 degrees)
                    direction_changes += 1

            erratic_ratio = direction_changes / len(directions) if len(directions) > 0 else 0
            if erratic_ratio < self.fly_erratic_threshold:
                return False

        return True

    def merge_nearby_contours(self, contours, merge_distance=25):
        """Merge contours that are close to each other to prevent multiple detections of the same object"""
        if len(contours) < 2:
            return contours

        merged_contours = []
        used_indices = set()

        for i, contour1 in enumerate(contours):
            if i in used_indices:
                continue

            # Get center of this contour
            M1 = cv2.moments(contour1)
            if M1["m00"] == 0:
                continue
            center1 = (int(M1["m10"] / M1["m00"]), int(M1["m01"] / M1["m00"]))

            # Find all nearby contours to merge
            contours_to_merge = [contour1]
            merge_indices = {i}

            for j, contour2 in enumerate(contours):
                if j <= i or j in used_indices:
                    continue

                M2 = cv2.moments(contour2)
                if M2["m00"] == 0:
                    continue
                center2 = (int(M2["m10"] / M2["m00"]), int(M2["m01"] / M2["m00"]))

                distance = np.sqrt((center1[0] - center2[0])**2 + (center1[1] - center2[1])**2)

                if distance < merge_distance:
                    contours_to_merge.append(contour2)
                    merge_indices.add(j)

            # If we found contours to merge, combine them
            if len(contours_to_merge) > 1:
                # Combine all points from nearby contours
                all_points = []
                for contour in contours_to_merge:
                    all_points.extend(contour.reshape(-1, 2))

                # Create convex hull of all points
                if len(all_points) > 0:
                    all_points = np.array(all_points)
                    hull = cv2.convexHull(all_points)
                    merged_contours.append(hull)
            else:
                merged_contours.append(contour1)

            used_indices.update(merge_indices)

        return merged_contours

    def remove_duplicate_detections(self, detections, min_distance=30):
        """Remove detections that are too close to each other (likely same object)"""
        if len(detections) <= 1:
            return detections

        filtered_detections = []

        for detection in detections:
            is_duplicate = False
            detection_center = detection['center']

            # Check if this detection is too close to any already accepted detection
            for accepted in filtered_detections:
                accepted_center = accepted['center']
                distance = self.calculate_distance(detection_center, accepted_center)

                if distance < min_distance:
                    # Keep the larger detection (likely more complete)
                    if detection['area'] > accepted['area']:
                        # Replace the smaller one
                        filtered_detections.remove(accepted)
                        filtered_detections.append(detection)
                    is_duplicate = True
                    break

            if not is_duplicate:
                filtered_detections.append(detection)

        return filtered_detections

    def detect_flies(self, frame):
        """Detect flies using specific fly characteristics and behavior"""
        self.frame_count += 1

        # Don't detect anything until background is stable
        if self.frame_count < self.min_frames_stable:
            return 0, []

        # Convert to grayscale
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        # Apply background subtraction
        fg_mask = self.bg_subtractor.apply(gray)

        # More aggressive morphological operations to merge nearby parts of same object
        kernel_close = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        kernel_open = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))

        # First close to connect nearby parts of same object
        fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_CLOSE, kernel_close)
        # Then open to remove noise
        fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_OPEN, kernel_open)
        # Another close with smaller kernel to smooth
        fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_CLOSE, kernel_open)

        # Find contours
        contours, _ = cv2.findContours(fg_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        # Merge nearby contours BEFORE processing them to prevent multiple detections of same fly
        merged_contours = self.merge_nearby_contours(contours, merge_distance=30)

        if self.debug_mode and len(contours) != len(merged_contours):
            print(f"Merged contours: {len(contours)} -> {len(merged_contours)}")

        potential_flies = []

        for contour in merged_contours:
            area = cv2.contourArea(contour)

            # More restrictive size filtering
            if 3 <= area <= 200:  # Smaller range to avoid large objects
                x, y, w, h = cv2.boundingRect(contour)

                # Skip very large objects more aggressively
                if w > 50 or h > 50:
                    continue

                # Skip very elongated objects (likely not flies)
                aspect_ratio = w / h if h > 0 else 1
                if aspect_ratio < 0.3 or aspect_ratio > 3.0:
                    continue

                center_x = x + w // 2
                center_y = y + h // 2

                # Check if object is dark enough (flies are typically dark)
                roi_gray = gray[y:y+h, x:x+w]
                bg_sample_size = 15  # Smaller sample for better accuracy

                # Sample background around the object
                bg_x1 = max(0, x - bg_sample_size)
                bg_y1 = max(0, y - bg_sample_size)
                bg_x2 = min(gray.shape[1], x + w + bg_sample_size)
                bg_y2 = min(gray.shape[0], y + h + bg_sample_size)

                bg_roi = gray[bg_y1:bg_y2, bg_x1:bg_x2]

                darkness_ratio = 1.0  # Default if calculation fails
                if roi_gray.size > 0 and bg_roi.size > 0:
                    object_darkness = np.mean(roi_gray)
                    bg_brightness = np.mean(bg_roi)

                    # Skip if object isn't significantly darker than background
                    if bg_brightness > 0:
                        darkness_ratio = object_darkness / bg_brightness
                        if darkness_ratio > self.min_darkness_ratio:
                            continue

                # Object passed initial filters
                potential_flies.append({
                    'center': (center_x, center_y),
                    'bbox': (x, y, w, h),
                    'area': area,
                    'darkness_ratio': darkness_ratio
                })

        # Additional filtering to prevent multiple detections of same object
        filtered_flies = self.remove_duplicate_detections(potential_flies, min_distance=60)

        if self.debug_mode and len(potential_flies) != len(filtered_flies):
            print(f"Filtered duplicates: {len(potential_flies)} -> {len(filtered_flies)}")

        return len(filtered_flies), filtered_flies

    def draw_tracked_flies(self, frame):
        """Draw tracked objects: GREEN for confirmed flies, RED for other movement"""
        for track_id, track in self.tracks.items():
            position = track['position']
            bbox = track['bbox']

            # Color coding: Green for confirmed flies, Red for other movement
            if track.get('confirmed_fly', False):
                color = (0, 255, 0)  # GREEN for confirmed flies
                label = f"FLY {track_id}"
                thickness = 3
            else:
                color = (0, 0, 255)  # RED for unconfirmed/other movement
                label = f"? {track_id}"
                thickness = 2

            # Draw bounding box
            x, y, w, h = bbox
            cv2.rectangle(frame, (x, y), (x + w, y + h), color, thickness)

            # Draw center point
            cv2.circle(frame, position, 3, color, -1)

            # Draw label above the object
            cv2.putText(frame, label,
                       (position[0] - 15, position[1] - 10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)

            # Show behavior analysis status
            if track_id in self.movement_history:
                points = len(self.movement_history[track_id])
                status = f"({points}/{self.behavior_window})"
                cv2.putText(frame, status,
                           (position[0] - 10, position[1] + 15),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.3, color, 1)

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

        # Count confirmed flies and total tracks
        confirmed_flies = sum(1 for track in self.tracks.values() if track.get('confirmed_fly', False))
        unconfirmed_tracks = len(self.tracks) - confirmed_flies

        stats = [
            f"Status: {stability_status}",
            f"Confirmed flies (GREEN): {confirmed_flies}",
            f"Other movement (RED): {unconfirmed_tracks}",
            f"Total unique flies: {self.unique_fly_count}",
            f"Runtime: {runtime_str}",
            f"Rate: {self.unique_fly_count/max(runtime/60, 0.1):.1f} flies/min"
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
                    'unique_flies_detected': self.unique_fly_count,
                    'total_track_events': len(self.detection_log),
                    'average_per_minute': self.unique_fly_count / max(runtime/60, 0.1),
                    'average_per_hour': self.unique_fly_count / max(runtime/3600, 0.1),
                    'active_tracks_at_end': len(self.tracks)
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
        print(f"Unique flies detected: {self.unique_fly_count}")
        print(f"Total tracking events: {len(self.detection_log)}")
        print(f"Session duration: {int(runtime//3600)}h {int((runtime%3600)//60)}m {int(runtime%60)}s")
        print(f"Average rate: {self.unique_fly_count/max(runtime/60, 0.1):.1f} unique flies per minute")
        print(f"Average rate: {self.unique_fly_count/max(runtime/3600, 0.1):.1f} unique flies per hour")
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

            # Update tracking system
            current_visible = self.update_tracks(fly_positions)

            # Draw tracked flies with unique colors and IDs
            self.draw_tracked_flies(frame)

            # Display statistics
            self.display_stats(frame, current_visible)

            # Show instructions
            cv2.putText(frame, "Press 'q'=quit, 's'=save, 'r'=reset, '+'/'-'=sensitivity, 'd'=debug",
                       (10, frame.shape[0] - 40),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 2)
            cv2.putText(frame, "FLY-SPECIFIC MODE: GREEN=confirmed flies, RED=other movement",
                       (10, frame.shape[0] - 20),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (100, 255, 100), 2)

            cv2.imshow("Fly Counter", frame)

            key = cv2.waitKey(1) & 0xFF
            if key == ord('q') or key == 27:  # 'q' or ESC
                break
            elif key == ord('s'):
                self.save_data()
            elif key == ord('r'):
                self.unique_fly_count = 0
                self.tracks = {}
                self.next_track_id = 0
                self.detection_log = []
                self.session_start = time.time()
                print("Counter and tracking reset!")
            elif key == ord('+') or key == ord('='):
                self.min_darkness_ratio = max(0.3, self.min_darkness_ratio - 0.05)
                print(f"Increased sensitivity: darkness ratio = {self.min_darkness_ratio:.2f}")
            elif key == ord('-'):
                self.min_darkness_ratio = min(0.9, self.min_darkness_ratio + 0.05)
                print(f"Decreased sensitivity: darkness ratio = {self.min_darkness_ratio:.2f}")
            elif key == ord('d'):
                self.debug_mode = not self.debug_mode
                print(f"Debug mode: {'ON' if self.debug_mode else 'OFF'}")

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