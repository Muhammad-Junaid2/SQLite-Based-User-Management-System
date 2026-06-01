"""
validators.py — Input validation utilities.
"""

import re

EMAIL_RE = re.compile(r"^[\w.+-]+@[\w-]+\.[a-zA-Z]{2,}$")
PHONE_RE = re.compile(r"^\+?[\d\s\-()]{7,15}$")


def validate_username(v: str):
    v = v.strip()
    if len(v) < 3:
        return False, "Username must be at least 3 characters."
    if len(v) > 32:
        return False, "Username must be at most 32 characters."
    if not re.match(r"^[a-zA-Z0-9_]+$", v):
        return False, "Username may only contain letters, digits, and underscores."
    return True, v


def validate_email(v: str):
    v = v.strip().lower()
    if not EMAIL_RE.match(v):
        return False, "Invalid email address."
    return True, v


def validate_password(v: str):
    if len(v) < 8:
        return False, "Password must be at least 8 characters."
    if not re.search(r"[A-Z]", v):
        return False, "Password must contain at least one uppercase letter."
    if not re.search(r"[a-z]", v):
        return False, "Password must contain at least one lowercase letter."
    if not re.search(r"\d", v):
        return False, "Password must contain at least one digit."
    if not re.search(r"[!@#$%^&*()_+\-=\[\]{};':\"\\|,.<>\/?]", v):
        return False, "Password must contain at least one special character."
    return True, v


def validate_phone(v: str):
    v = v.strip()
    if v and not PHONE_RE.match(v):
        return False, "Invalid phone number."
    return True, v
