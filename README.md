# FlyRecon - Computer Vision Fly Counter

A secure, computer vision-based system to count flies detected by camera with ultra-strict detection algorithms to avoid false positives from human movement, hair, or clothing.

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![OpenCV](https://img.shields.io/badge/OpenCV-4.8+-green.svg)](https://opencv.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## Features

- **Advanced Object Tracking** - Each fly gets unique ID and color, prevents duplicate counting
- **Ultra-strict detection** - Specifically tuned to ignore human movement, hair, and clothing
- **Mobile camera support** - Use Android phones with IP Webcam app
- **Real-time tracking display** with colored bounding boxes and IDs
- **Secure file handling** - Protection against path traversal and injection attacks
- **Data visualization** - Generate charts and comprehensive reports
- **Background stabilization** - Waits for stable background before detection
- **Resource management** - Proper cleanup and error handling

## Quick Start

### 1. Clone Repository
```bash
git clone https://github.com/yourusername/FlyRecon.git
cd FlyRecon
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Run Fly Counter
```bash
python3 fly_counter.py
```

Select camera source:
- **Option 1**: USB webcam
- **Option 2**: Android phone (simplified IP setup)

### 4. View Results
```bash
# Basic usage
python3 data_visualizer.py

# With custom data file
python3 data_visualizer.py --data-file custom_data.json
```

## System Requirements

- **Python 3.8+**
- **OpenCV 4.8+**
- **Camera**: USB webcam or Android phone with IP Webcam app
- **OS**: Windows, macOS, or Linux

## Usage Instructions

### Controls (Fly Counter)
While running the fly counter:
- **'q'** or **ESC** - Quit and show summary
- **'s'** - Save current data
- **'r'** - Reset counter and tracking
- **'+'** - Increase sensitivity (lower darkness threshold)
- **'-'** - Decrease sensitivity (higher darkness threshold)

### Important Usage Notes
1. **Wait for "READY" status** (first 150 frames for background stabilization)
2. **Position camera** where flies are expected
3. **Normal activity OK** - system filters out cats, people, shadows automatically
4. **Maintain consistent lighting** for optimal detection
5. **Watch color coding**: GREEN boxes = confirmed flies, RED boxes = other movement
6. **Run for at least 30 minutes** for meaningful behavioral analysis

### Mobile Phone Setup (Android)
1. Install **"IP Webcam"** app from Google Play Store
2. Open app and tap **"Start server"**
3. Note the IP address shown (e.g., `http://192.168.1.157:8080`)
4. Run fly counter, select **Option 2**
5. Enter **only the last number** (e.g., `157`)

## Fly-Specific Detection Algorithm

### Fly Characteristics Detection
The system identifies flies by their unique behavioral and visual characteristics:

**Visual Properties:**
- **Darkness**: Flies are typically darker than background (adjustable threshold)
- **Size filtering**: 2-500 pixel area (accommodates flies at different distances)
- **Large object rejection**: Eliminates cats, shadows, clouds (>100px dimensions)

**Behavioral Analysis:**
- **Movement speed**: 2-100 pixels/frame (typical fly speed range)
- **Erratic movement**: Frequent direction changes (>30% direction changes >60°)
- **Persistence**: Tracks behavior over 10 frames before confirmation

### Smart Tracking System
- **Color coding**: 🟢 GREEN = confirmed flies, 🔴 RED = other movement
- **Behavioral confirmation**: Objects must exhibit fly-like behavior to be counted
- **Automatic filtering**: Cats, shadows, clouds rejected based on size/behavior
- **Duplicate prevention**: Same fly tracked continuously, counted only once
- **Background stability**: 150-frame stabilization period

### What Gets Filtered Out:
- **Cats & large animals**: Too large, wrong movement pattern
- **Shadows & clouds**: Too large, slow/gradual movement
- **Stationary objects**: No movement or too slow
- **Hair & clothing**: Wrong movement pattern, typically lighter colored

This approach specifically targets fly characteristics while rejecting common false positives.

## Output Files

- **`fly_count_data.json`** - Raw counting data with timestamps
- **`fly_count_report.txt`** - Comprehensive analysis summary
- **`fly_count_summary.png`** - Statistical visualization charts

## Data Visualization

The data visualizer provides:
- **Session summary** with unique fly counts and tracking statistics
- **Timeline charts** showing detection patterns over time
- **Hourly distribution** analysis
- **Track event analysis** for identifying activity peaks

### New Tracking Metrics
- **Unique flies detected**: Total number of individual flies seen
- **Track events**: Individual tracking actions (new fly detected, track updated, etc.)
- **Active tracks**: Number of flies currently being tracked
- **Track persistence**: How long flies remain visible

```bash
# Generate comprehensive report
python3 data_visualizer.py
# Select option 3: "Generate Both (Recommended)"
```

## Security Features

- **Input validation** for all user inputs
- **Path sanitization** to prevent directory traversal attacks
- **File size limits** (10MB maximum for data files)
- **JSON structure validation**
- **Secure filename handling**
- **Resource cleanup** and proper error handling

## Troubleshooting

### Common Issues

**High False Positive Rate**
- Ensure you're completely out of camera view
- Wait for "READY" status before expecting accurate counting
- Reduce sensitivity with '-' key if needed

**No Flies Detected**
- Check camera positioning and lighting
- Increase sensitivity with '+' key
- Ensure flies are within the detection size range (very small objects)

**Mobile Camera Connection Failed**
- Verify phone and computer are on same WiFi network
- Check IP address from IP Webcam app
- Ensure firewall isn't blocking port 8080

**Performance Issues**
- Close other applications using the camera
- Reduce camera resolution if possible
- Ensure adequate system resources

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/improvement`)
3. Make your changes with proper security considerations
4. Add tests for new functionality
5. Submit a pull request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- Built with OpenCV for computer vision capabilities
- Uses matplotlib and pandas for data visualization
- Inspired by the need for accurate, automated fly monitoring

## Support

For issues, feature requests, or questions:
- Open an issue on GitHub
- Ensure you include system information and error messages
- Follow the issue template for faster resolution