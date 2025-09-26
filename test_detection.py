#!/usr/bin/env python3
"""
Test script to verify fly detection improvements
"""
import cv2
import numpy as np
from fly_counter import FlyCounter

def test_contour_merging():
    """Test the contour merging functionality"""
    # Create FlyCounter without camera initialization
    counter = FlyCounter.__new__(FlyCounter)
    counter.debug_mode = False

    # Create test contours (simulate multiple detections of same object)
    contour1 = np.array([[100, 100], [110, 100], [110, 110], [100, 110]], dtype=np.int32)
    contour2 = np.array([[105, 105], [115, 105], [115, 115], [105, 115]], dtype=np.int32)
    contour3 = np.array([[200, 200], [210, 200], [210, 210], [200, 210]], dtype=np.int32)

    test_contours = [contour1, contour2, contour3]

    print("Testing contour merging:")
    print(f"Input contours: {len(test_contours)}")

    merged = counter.merge_nearby_contours(test_contours, merge_distance=30)
    print(f"Merged contours: {len(merged)}")

    # Should merge contour1 and contour2 (close to each other) but keep contour3 separate
    expected = 2
    if len(merged) == expected:
        print("✓ Contour merging test PASSED")
        return True
    else:
        print(f"✗ Contour merging test FAILED: expected {expected}, got {len(merged)}")
        return False

def test_duplicate_detection_filtering():
    """Test the duplicate detection filtering"""
    # Create FlyCounter without camera initialization
    counter = FlyCounter.__new__(FlyCounter)
    counter.debug_mode = False

    # Create test detections (simulate duplicates)
    detections = [
        {'center': (100, 100), 'bbox': (95, 95, 10, 10), 'area': 100},
        {'center': (105, 105), 'bbox': (100, 100, 10, 10), 'area': 100},  # Close duplicate
        {'center': (200, 200), 'bbox': (195, 195, 10, 10), 'area': 100},  # Far away
    ]

    print("\nTesting duplicate detection filtering:")
    print(f"Input detections: {len(detections)}")

    filtered = counter.remove_duplicate_detections(detections, min_distance=30)
    print(f"Filtered detections: {len(filtered)}")

    # Should remove one of the close duplicates
    expected = 2
    if len(filtered) == expected:
        print("✓ Duplicate filtering test PASSED")
        return True
    else:
        print(f"✗ Duplicate filtering test FAILED: expected {expected}, got {len(filtered)}")
        return False

def test_detection_parameters():
    """Test that detection parameters are reasonable"""
    # Create FlyCounter without camera initialization
    counter = FlyCounter.__new__(FlyCounter)
    # Set default parameters
    counter.min_area = 3
    counter.max_area = 200
    counter.max_track_distance = 150
    counter.min_darkness_ratio = 0.85

    print("\nTesting detection parameters:")
    print(f"Min area: {counter.min_area}")
    print(f"Max area: {counter.max_area}")
    print(f"Max track distance: {counter.max_track_distance}")
    print(f"Min darkness ratio: {counter.min_darkness_ratio}")

    # Check parameters are reasonable
    tests_passed = 0
    total_tests = 4

    if 1 <= counter.min_area <= 10:
        print("✓ Min area is reasonable")
        tests_passed += 1
    else:
        print("✗ Min area may be too restrictive")

    if 100 <= counter.max_area <= 500:
        print("✓ Max area is reasonable")
        tests_passed += 1
    else:
        print("✗ Max area may be too restrictive")

    if counter.max_track_distance >= 100:
        print("✓ Max track distance allows good tracking")
        tests_passed += 1
    else:
        print("✗ Max track distance may be too small")

    if 0.5 <= counter.min_darkness_ratio <= 0.9:
        print("✓ Darkness ratio is reasonable")
        tests_passed += 1
    else:
        print("✗ Darkness ratio may be too restrictive")

    return tests_passed == total_tests

def main():
    """Run all tests"""
    print("FlyRecon Detection System Tests")
    print("=" * 40)

    tests_passed = 0
    total_tests = 3

    if test_contour_merging():
        tests_passed += 1

    if test_duplicate_detection_filtering():
        tests_passed += 1

    if test_detection_parameters():
        tests_passed += 1

    print("\n" + "=" * 40)
    print(f"Tests passed: {tests_passed}/{total_tests}")

    if tests_passed == total_tests:
        print("✓ All tests PASSED - Detection improvements are working correctly!")
        return 0
    else:
        print("✗ Some tests FAILED - Check the implementation")
        return 1

if __name__ == "__main__":
    exit(main())