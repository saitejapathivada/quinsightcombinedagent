#!/usr/bin/env python3
"""
Helper script to Base64 encode passwords for dev.json

Usage:
    python scripts/encode_password.py <password>
    
Example:
    python scripts/encode_password.py "MyPassword123!"
"""

import sys
import base64

def encode_password(password: str) -> str:
    """Encode a password using Base64."""
    return base64.b64encode(password.encode('utf-8')).decode('utf-8')

def decode_password(encoded: str) -> str:
    """Decode a Base64 encoded password."""
    return base64.b64decode(encoded).decode('utf-8')

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python encode_password.py <password>")
        sys.exit(1)
    
    password = sys.argv[1]
    encoded = encode_password(password)
    
    print(f"Original password: {password}")
    print(f"Encoded (Base64): {encoded}")
    print("\nTo use in dev.json, set:")
    print(f'  "password": "{encoded}",')
    print(f'  "password_encoded": true,')

