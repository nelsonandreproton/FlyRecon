# Security Policy

## Supported Versions

We actively maintain security for the following versions:

| Version | Supported          |
| ------- | ------------------ |
| 1.0.x   | :white_check_mark: |

## Security Features

FlyRecon includes several security measures:

- **Input Validation**: All user inputs are validated and sanitized
- **Path Sanitization**: File operations are protected against directory traversal
- **Resource Management**: Proper cleanup and error handling
- **File Size Limits**: Protection against large file attacks (10MB limit)
- **JSON Validation**: Structure validation for data files
- **Secure Networking**: IP address validation for mobile camera connections

## Reporting a Vulnerability

If you discover a security vulnerability, please report it responsibly:

1. **Do NOT** open a public issue
2. Email security details to: [your-email@domain.com]
3. Include:
   - Description of the vulnerability
   - Steps to reproduce
   - Potential impact
   - Suggested fix (if any)

## Response Timeline

- **Initial Response**: Within 48 hours
- **Status Update**: Within 7 days
- **Fix Timeline**: Critical issues within 30 days

## Security Best Practices

When using FlyRecon:

1. **Network Security**:
   - Only use on trusted networks
   - Ensure mobile camera connections are on local network
   - Consider firewall rules for port 8080

2. **File Security**:
   - Run with minimal necessary permissions
   - Store data files in secure locations
   - Regularly clean up old data files

3. **Camera Security**:
   - Secure physical access to cameras
   - Use strong WiFi passwords for mobile cameras
   - Monitor for unauthorized access

## Known Security Considerations

1. **Mobile Camera**: Uses unencrypted HTTP connection to phone camera
2. **Local Files**: Data files are stored unencrypted
3. **Network Access**: Requires network access for mobile camera functionality

## Security Updates

Security patches will be released as:
- Patch versions for minor security issues
- Minor versions for moderate security improvements
- Major versions for significant security overhauls

Subscribe to releases to stay informed about security updates.

## Compliance

This project follows:
- OWASP secure coding practices
- Input validation best practices
- Secure file handling standards
- Responsible disclosure guidelines