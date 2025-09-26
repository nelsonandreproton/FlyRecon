#!/usr/bin/env python3
"""
FlyRecon Installation Verification Script
Verifies that all dependencies and functionality work correctly.
"""

import sys
import os
import importlib

def check_python_version():
    """Check if Python version is compatible"""
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        return False, f"Python {version.major}.{version.minor} (requires 3.8+)"
    return True, f"Python {version.major}.{version.minor}.{version.micro}"

def check_dependencies():
    """Check if all required dependencies are available"""
    dependencies = {
        'cv2': 'opencv-python',
        'numpy': 'numpy',
        'matplotlib': 'matplotlib',
        'pandas': 'pandas'
    }

    results = {}
    for module, package in dependencies.items():
        try:
            mod = importlib.import_module(module)
            version = getattr(mod, '__version__', 'unknown')
            results[package] = (True, version)
        except ImportError:
            results[package] = (False, 'not installed')

    return results

def check_core_functionality():
    """Test core functionality without camera"""
    try:
        # Test imports
        from fly_counter import FlyCounter
        from data_visualizer import FlyCountVisualizer  # noqa: F401

        # Test security functions
        counter = FlyCounter.__new__(FlyCounter)

        # Test IP validation
        valid_ip = counter.validate_ip_segment('100')
        assert valid_ip == 100

        try:
            counter.validate_ip_segment('999')
            return False, "IP validation should have failed for 999"
        except ValueError:
            pass  # Expected

        # Test filename sanitization
        safe_name = counter.sanitize_filename('../../../etc/passwd')
        assert 'passwd.json' in safe_name
        assert '..' not in safe_name

        return True, "Core functionality verified"

    except Exception as e:
        return False, f"Core functionality test failed: {e}"

def check_files():
    """Check that all required files are present"""
    required_files = [
        'fly_counter.py',
        'data_visualizer.py',
        'requirements.txt',
        'README.md',
        'LICENSE',
        'SECURITY.md',
        'CONTRIBUTING.md',
        '.gitignore'
    ]

    missing_files = []
    for file in required_files:
        if not os.path.exists(file):
            missing_files.append(file)

    if missing_files:
        return False, f"Missing files: {', '.join(missing_files)}"
    return True, "All required files present"

def main():
    """Run all verification checks"""
    print("FlyRecon Installation Verification")
    print("=" * 40)

    # Check Python version
    success, result = check_python_version()
    print(f"Python Version: {result} {'✓' if success else '✗'}")
    if not success:
        print("ERROR: Python 3.8+ required")
        return 1

    # Check dependencies
    print("\nDependency Check:")
    deps = check_dependencies()
    all_deps_ok = True
    for package, (success, version) in deps.items():
        status = '✓' if success else '✗'
        print(f"  {package}: {version} {status}")
        if not success:
            all_deps_ok = False

    if not all_deps_ok:
        print("\nERROR: Missing dependencies. Run: pip install -r requirements.txt")
        return 1

    # Check files
    success, result = check_files()
    print(f"\nFile Check: {result} {'✓' if success else '✗'}")
    if not success:
        return 1

    # Check core functionality
    success, result = check_core_functionality()
    print(f"Functionality Check: {result} {'✓' if success else '✗'}")
    if not success:
        return 1

    print("\n" + "=" * 40)
    print("✓ All checks passed! FlyRecon is ready to use.")
    print("\nNext steps:")
    print("1. Run: python3 fly_counter.py")
    print("2. Generate reports: python3 data_visualizer.py")
    print("3. Read README.md for detailed usage instructions")

    return 0

if __name__ == "__main__":
    sys.exit(main())