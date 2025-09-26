# FlyRecon - Computer Vision Fly Counter

A secure, computer vision-based system to count flies detected by camera with ultra-strict detection algorithms to avoid false positives from human movement, hair, or clothing.

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![OpenCV](https://img.shields.io/badge/OpenCV-4.8+-green.svg)](https://opencv.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## Features

- **Ultra-strict detection** - Specifically tuned to ignore human movement, hair, and clothing
- **Mobile camera support** - Use Android phones with IP Webcam app
- **Real-time counting** with live statistics display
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
- **'r'** - Reset counter
- **'+'** - Increase sensitivity
- **'-'** - Decrease sensitivity

### Important Usage Notes
1. **Stay completely out of camera view** during counting
2. **Wait for "READY" status** (first 100 frames for background stabilization)
3. **Position camera** where flies are expected, avoid high-traffic areas
4. **Maintain consistent lighting** for optimal detection
5. **Run for at least 30 minutes** for meaningful data

### Mobile Phone Setup (Android)
1. Install **"IP Webcam"** app from Google Play Store
2. Open app and tap **"Start server"**
3. Note the IP address shown (e.g., `http://192.168.1.157:8080`)
4. Run fly counter, select **Option 2**
5. Enter **only the last number** (e.g., `157`)

## Detection Algorithm

The system uses ultra-strict computer vision parameters:
- **Size**: 4-12 pixel area, maximum 8x8 pixel dimensions
- **Shape**: Nearly circular (aspect ratio 0.7-1.4)
- **Isolation**: Must not be part of larger movement patterns
- **Background**: 100-frame stabilization period
- **Noise filtering**: Multiple morphological operations and blur filters

This conservative approach may miss some flies but virtually eliminates false positives from human movement, hair, or clothing.

## Output Files

- **`fly_count_data.json`** - Raw counting data with timestamps
- **`fly_count_report.txt`** - Comprehensive analysis summary
- **`fly_count_summary.png`** - Statistical visualization charts

## Data Visualization

The data visualizer provides:
- **Session summary** with total counts and rates
- **Timeline charts** showing detection patterns over time
- **Hourly distribution** analysis
- **Detection burst analysis** for identifying activity peaks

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