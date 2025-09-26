# Contributing to FlyRecon

Thank you for your interest in contributing to FlyRecon! This document provides guidelines for contributing to the project.

## Code of Conduct

By participating in this project, you agree to maintain a respectful and inclusive environment for all contributors.

## Getting Started

1. **Fork the repository** on GitHub
2. **Clone your fork** locally:
   ```bash
   git clone https://github.com/yourusername/FlyRecon.git
   cd FlyRecon
   ```
3. **Create a virtual environment**:
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```
4. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

## Development Guidelines

### Code Quality

- **Follow PEP 8** Python style guidelines
- **Add docstrings** to all functions and classes
- **Include type hints** where appropriate
- **Write descriptive variable names**
- **Keep functions focused** and under 50 lines when possible

### Security Requirements

All contributions must maintain security standards:

- **Validate all inputs** from users or external sources
- **Sanitize file paths** to prevent directory traversal
- **Use secure file operations** with proper error handling
- **Limit resource usage** (file sizes, memory, etc.)
- **Log security events** appropriately
- **Never expose sensitive information** in error messages

### Testing

- **Test all new functionality** before submitting
- **Include error case testing**
- **Verify security measures** work as expected
- **Test on multiple platforms** if possible

### Computer Vision Improvements

When modifying detection algorithms:

- **Maintain strict false positive prevention**
- **Document parameter changes** and their effects
- **Test with various lighting conditions**
- **Consider computational efficiency**
- **Preserve existing functionality**

## Contribution Process

### 1. Choose an Issue
- Look for issues labeled "good first issue" for beginners
- Comment on the issue to indicate you're working on it
- Ask questions if requirements are unclear

### 2. Create a Feature Branch
```bash
git checkout -b feature/description-of-change
```

### 3. Make Your Changes
- Follow the development guidelines above
- Make focused, logical commits
- Write clear commit messages

### 4. Test Your Changes
```bash
# Test basic functionality
python3 fly_counter.py
python3 data_visualizer.py

# Test security functions
python3 -c "from fly_counter import FlyCounter; print('Security tests passed')"
```

### 5. Submit a Pull Request
- **Push to your fork**:
  ```bash
  git push origin feature/description-of-change
  ```
- **Create a pull request** with:
  - Clear description of changes
  - Reference to related issues
  - Screenshots/videos if UI changes
  - Test results summary

## Types of Contributions

### Bug Fixes
- **Describe the bug** clearly
- **Provide reproduction steps**
- **Include the fix** with explanation
- **Test the fix** thoroughly

### Feature Enhancements
- **Discuss large changes** in an issue first
- **Maintain backward compatibility**
- **Update documentation** as needed
- **Consider security implications**

### Documentation Improvements
- **Fix typos and grammar**
- **Add missing information**
- **Improve clarity**
- **Add examples where helpful**

### Security Improvements
- **Follow responsible disclosure** for vulnerabilities
- **Test security measures** thoroughly
- **Document security considerations**
- **Update SECURITY.md** if needed

## Code Review Process

1. **Automated checks** will run on your PR
2. **Maintainer review** for code quality and security
3. **Feedback incorporation** - address review comments
4. **Final approval** and merge

## Release Process

- **Semantic versioning** (MAJOR.MINOR.PATCH)
- **Security patches** as patch releases
- **Feature additions** as minor releases
- **Breaking changes** as major releases

## Common Patterns

### Error Handling
```python
try:
    # risky operation
    result = operation()
except SpecificException as e:
    logging.error(f"Operation failed: {str(e)}")
    raise RuntimeError("User-friendly error message")
```

### File Operations
```python
def safe_file_operation(filename):
    safe_filename = self.sanitize_filename(filename)
    try:
        with open(safe_filename, 'r') as f:
            return f.read()
    except Exception as e:
        logging.error(f"File operation failed: {str(e)}")
        raise
```

### Input Validation
```python
def validate_input(value, min_val, max_val):
    try:
        num = int(value)
        if min_val <= num <= max_val:
            return num
        else:
            raise ValueError(f"Value must be between {min_val}-{max_val}")
    except (ValueError, TypeError):
        raise ValueError("Invalid input format")
```

## Getting Help

- **GitHub Issues**: For bugs and feature requests
- **Discussions**: For questions and general discussion
- **Security Issues**: Email security@flyrecon.com

## Recognition

Contributors will be acknowledged in:
- Release notes for significant contributions
- README.md contributors section
- Special recognition for security improvements

Thank you for helping make FlyRecon better and more secure!