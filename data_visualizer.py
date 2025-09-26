import json
import matplotlib.pyplot as plt
import pandas as pd
from datetime import datetime
import numpy as np
import os
import re
import logging
import argparse

class FlyCountVisualizer:
    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB limit

    def __init__(self, data_file="fly_count_data.json"):
        # Configure logging
        logging.basicConfig(level=logging.ERROR,
                          format='%(asctime)s - %(levelname)s - %(message)s')

        self.data_file = self.sanitize_filename(data_file)
        self.data = None
        self.load_data()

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

    def safe_json_load(self, file_path):
        """Safely load JSON with size and structure validation"""
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")

        if os.path.getsize(file_path) > self.MAX_FILE_SIZE:
            raise ValueError("File too large (>10MB)")

        with open(file_path, 'r') as f:
            data = json.load(f)

        # Validate expected structure
        if not isinstance(data, dict):
            raise ValueError("Invalid JSON structure: root must be object")

        required_keys = {'session_info', 'statistics', 'detection_log'}
        if not required_keys.issubset(data.keys()):
            raise ValueError(f"Invalid JSON structure: missing required keys {required_keys}")

        # Check if this is new tracking format
        stats = data.get('statistics', {})
        if 'unique_flies_detected' not in stats and 'total_detections' in stats:
            # Convert old format to new format for compatibility
            data['statistics']['unique_flies_detected'] = stats.get('total_detections', 0)
            data['statistics']['total_track_events'] = len(data.get('detection_log', []))

        return data

    def load_data(self):
        """Load fly count data from JSON file with security validation"""
        try:
            self.data = self.safe_json_load(self.data_file)
            print(f"Loaded data from {self.data_file}")
        except FileNotFoundError:
            print(f"Data file not found. Run fly counter first.")
            self.data = None
        except (json.JSONDecodeError, ValueError) as e:
            logging.error(f"Data loading error: {str(e)}")
            print("Error: Invalid or corrupted data file.")
            self.data = None
        except Exception as e:
            logging.error(f"Unexpected error loading data: {str(e)}")
            print("Error: Failed to load data file.")
            self.data = None

    def create_summary_chart(self):
        """Create a summary chart of fly counting session"""
        if not self.data:
            print("No data available")
            return

        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(15, 10))

        # 1. Session Summary
        session = self.data.get('session_info', {})
        stats = self.data.get('statistics', {})

        unique_flies = stats.get('unique_flies_detected', stats.get('total_detections', 0))
        ax1.text(0.1, 0.8, f"Unique Flies Detected: {unique_flies}",
                fontsize=14, fontweight='bold')
        ax1.text(0.1, 0.6, f"Session Duration: {session.get('duration_formatted', 'Unknown')}",
                fontsize=12)
        ax1.text(0.1, 0.4, f"Average Rate: {stats.get('average_per_minute', 0):.1f} flies/min",
                fontsize=12)
        ax1.text(0.1, 0.2, f"Track Events: {stats.get('total_track_events', len(self.data.get('detection_log', [])))}",
                fontsize=12)
        ax1.set_xlim(0, 1)
        ax1.set_ylim(0, 1)
        ax1.set_title('Session Summary', fontweight='bold')
        ax1.axis('off')

        # 2. Detection Timeline
        detections = self.data.get('detection_log', [])
        if detections:
            timestamps = [datetime.fromisoformat(d['timestamp']) for d in detections]
            counts = [d['count'] for d in detections]

            ax2.plot(timestamps, counts, 'b-', alpha=0.7)
            ax2.fill_between(timestamps, counts, alpha=0.3)
            ax2.set_title('Fly Detections Over Time', fontweight='bold')
            ax2.set_xlabel('Time')
            ax2.set_ylabel('Flies Detected')
            ax2.tick_params(axis='x', rotation=45)
        else:
            ax2.text(0.5, 0.5, 'No detection timeline data', ha='center', va='center')
            ax2.set_title('Detection Timeline (No Data)', fontweight='bold')

        # 3. Detection Rate Histogram
        if detections:
            hourly_counts = {}
            for d in detections:
                hour = datetime.fromisoformat(d['timestamp']).hour
                hourly_counts[hour] = hourly_counts.get(hour, 0) + d['count']

            hours = list(hourly_counts.keys())
            counts = list(hourly_counts.values())

            ax3.bar(hours, counts, alpha=0.7, color='green')
            ax3.set_title('Detections by Hour of Day', fontweight='bold')
            ax3.set_xlabel('Hour')
            ax3.set_ylabel('Total Flies')
        else:
            ax3.text(0.5, 0.5, 'No hourly data', ha='center', va='center')
            ax3.set_title('Hourly Distribution (No Data)', fontweight='bold')

        # 4. Detection Burst Analysis
        if detections and len(detections) > 1:
            detection_counts = [d['count'] for d in detections]
            ax4.hist(detection_counts, bins=max(1, max(detection_counts)),
                    alpha=0.7, color='orange', edgecolor='black')
            ax4.set_title('Distribution of Detection Events', fontweight='bold')
            ax4.set_xlabel('Flies per Detection Event')
            ax4.set_ylabel('Frequency')
        else:
            ax4.text(0.5, 0.5, 'No burst analysis data', ha='center', va='center')
            ax4.set_title('Detection Burst Analysis (No Data)', fontweight='bold')

        plt.tight_layout()

        try:
            safe_filename = self.sanitize_filename('fly_count_summary.png')
            # Remove .json extension and add .png
            safe_filename = safe_filename.replace('.json', '.png')
            plt.savefig(safe_filename, dpi=300, bbox_inches='tight')
            print(f"Chart saved to {safe_filename}")
        except Exception as e:
            logging.error(f"Failed to save chart: {str(e)}")
            print("Warning: Could not save chart file")

        plt.show()

    def generate_report(self):
        """Generate a text report"""
        if not self.data:
            print("No data available for report generation")
            return

        report = []
        report.append("=" * 50)
        report.append("FLY COUNTING REPORT")
        report.append("=" * 50)
        report.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("")

        # Session info
        session = self.data.get('session_info', {})
        stats = self.data.get('statistics', {})

        report.append("SESSION SUMMARY:")
        report.append(f"  Start time: {session.get('start_time', 'Unknown')}")
        report.append(f"  End time: {session.get('end_time', 'Unknown')}")
        report.append(f"  Duration: {session.get('duration_formatted', 'Unknown')}")
        report.append("")

        unique_flies = stats.get('unique_flies_detected', stats.get('total_detections', 0))
        report.append("DETECTION RESULTS:")
        report.append(f"  Unique flies detected: {unique_flies}")
        report.append(f"  Total tracking events: {stats.get('total_track_events', len(self.data.get('detection_log', [])))}")
        report.append(f"  Average per minute: {stats.get('average_per_minute', 0):.2f}")
        report.append(f"  Average per hour: {stats.get('average_per_hour', 0):.2f}")
        report.append("")

        # Detection analysis
        detections = self.data.get('detection_log', [])
        if detections:
            detection_counts = [d['count'] for d in detections]
            report.append("DETECTION ANALYSIS:")
            report.append(f"  Number of detection events: {len(detections)}")
            report.append(f"  Largest single detection: {max(detection_counts)} flies")
            report.append(f"  Average flies per event: {np.mean(detection_counts):.2f}")
            report.append("")

            # Peak activity analysis
            timestamps = [datetime.fromisoformat(d['timestamp']) for d in detections]
            hourly_activity = {}
            for ts, count in zip(timestamps, detection_counts):
                hour = ts.hour
                hourly_activity[hour] = hourly_activity.get(hour, 0) + count

            if hourly_activity:
                peak_hour = max(hourly_activity, key=hourly_activity.get)
                report.append("PEAK ACTIVITY:")
                report.append(f"  Most active hour: {peak_hour}:00 ({hourly_activity[peak_hour]} flies)")

                sorted_hours = sorted(hourly_activity.items(), key=lambda x: x[1], reverse=True)
                report.append("  Activity by hour:")
                for hour, count in sorted_hours:
                    report.append(f"    {hour:02d}:00 - {count} flies")
                report.append("")

        report.append("RECOMMENDATIONS:")
        unique_flies = stats.get('unique_flies_detected', stats.get('total_detections', 0))
        if unique_flies == 0:
            report.append("  • No flies detected - system may need calibration")
            report.append("  • Check camera positioning and detection sensitivity")
        elif unique_flies < 5:
            report.append("  • Low fly activity detected")
            report.append("  • Consider longer monitoring periods")
        elif unique_flies < 20:
            report.append("  • Moderate fly activity detected")
            report.append("  • Monitor during different times of day")
        else:
            report.append("  • Significant fly activity detected")
            report.append("  • Consider investigating fly sources and control measures")

        # Save report securely
        try:
            safe_filename = self.sanitize_filename('fly_count_report.txt')
            # Remove .json extension and add .txt
            safe_filename = safe_filename.replace('.json', '.txt')
            with open(safe_filename, 'w') as f:
                f.write('\n'.join(report))
            report_filename = safe_filename
        except Exception as e:
            logging.error(f"Failed to save report: {str(e)}")
            print("Warning: Could not save report file")
            report_filename = "report (not saved)"

        # Print key findings
        print("\n=== FLY COUNTING RESULTS ===")
        unique_flies = stats.get('unique_flies_detected', stats.get('total_detections', 0))
        print(f"Unique flies detected: {unique_flies}")
        print(f"Session duration: {session.get('duration_formatted', 'Unknown')}")
        print(f"Average rate: {stats.get('average_per_minute', 0):.1f} flies/minute")
        print(f"Report saved to: {report_filename}")
        print("Chart generated (see above for save status)")

def parse_arguments():
    """Parse and validate command line arguments"""
    parser = argparse.ArgumentParser(description='Visualize fly counting data')
    parser.add_argument('--data-file', '-f',
                       default='fly_count_data.json',
                       help='Data file to visualize (default: fly_count_data.json)')
    args = parser.parse_args()

    # Validate file extension
    if not args.data_file.endswith('.json'):
        raise ValueError("Data file must be a JSON file")

    return args.data_file

def main():
    """Main function to run data visualization"""
    try:
        data_file = parse_arguments()
    except ValueError as e:
        print(f"Error: {e}")
        return 1

    visualizer = FlyCountVisualizer(data_file)

    if visualizer.data is None:
        print("No data available. Please run the fly counter first:")
        print("  python3 fly_counter.py")
        return

    print("Fly Count Data Visualization")
    print("=" * 40)
    print("1. Generate Summary Chart")
    print("2. Generate Text Report")
    print("3. Generate Both (Recommended)")
    print("4. Exit")

    while True:
        try:
            choice = input("\nSelect option (1-4): ").strip()

            if choice == '1':
                visualizer.create_summary_chart()
            elif choice == '2':
                visualizer.generate_report()
            elif choice == '3':
                visualizer.create_summary_chart()
                visualizer.generate_report()
            elif choice == '4':
                print("Goodbye!")
                break
            else:
                print("Invalid choice. Please select 1-4.")

        except KeyboardInterrupt:
            print("\nGoodbye!")
            break
        except Exception as e:
            print(f"Error: {e}")

if __name__ == "__main__":
    main()