"""
database.py — SQLite data-access layer.
All raw SQL lives here; no other module touches the DB directly.
"""

import sqlite3
import hashlib
import secrets
import csv
import os
from datetime import datetime, timedelta
from contextlib import contextmanager

DB_PATH = "user_management.db"
MAX_LOGIN_ATTEMPTS = 5
LOCKOUT_MINUTES = 15


# ─────────────────────────────────────────────
# Connection helpers
# ─────────────────────────────────────────────

@contextmanager
def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# ─────────────────────────────────────────────
# Schema initialisation
# ─────────────────────────────────────────────

def init_db():
    with get_connection() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                username      TEXT    NOT NULL UNIQUE COLLATE NOCASE,
                email         TEXT    NOT NULL UNIQUE COLLATE NOCASE,
                password_hash TEXT    NOT NULL,
                salt          TEXT    NOT NULL,
                phone         TEXT,
                role          TEXT    NOT NULL DEFAULT 'User'
                                  CHECK(role IN ('Admin','User')),
                is_locked     INTEGER NOT NULL DEFAULT 0,
                lock_until    TEXT,
                created_at    TEXT    NOT NULL
            );

            CREATE TABLE IF NOT EXISTS login_attempts (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                username    TEXT NOT NULL COLLATE NOCASE,
                attempted_at TEXT NOT NULL,
                success     INTEGER NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS password_reset_tokens (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                token      TEXT    NOT NULL UNIQUE,
                expires_at TEXT    NOT NULL,
                used       INTEGER NOT NULL DEFAULT 0
            );
        """)
        # Seed default admin if no users exist
        cur = conn.execute("SELECT COUNT(*) FROM users")
        if cur.fetchone()[0] == 0:
            _create_user_internal(
                conn,
                username="admin",
                email="admin@system.local",
                password="Admin@1234",
                phone="0000000000",
                role="Admin",
            )


# ─────────────────────────────────────────────
# Password utilities
# ─────────────────────────────────────────────

def _hash_password(password: str, salt: str) -> str:
    return hashlib.sha256((salt + password).encode()).hexdigest()


def _make_salt() -> str:
    return secrets.token_hex(16)


# ─────────────────────────────────────────────
# Internal helpers
# ─────────────────────────────────────────────

def _create_user_internal(conn, *, username, email, password, phone, role):
    salt = _make_salt()
    pw_hash = _hash_password(password, salt)
    conn.execute(
        """INSERT INTO users (username, email, password_hash, salt, phone, role, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (username, email, pw_hash, salt, phone, role,
         datetime.now().isoformat(timespec="seconds")),
    )


# ─────────────────────────────────────────────
# Auth
# ─────────────────────────────────────────────

def register_user(username, email, password, phone, role="User"):
    """Returns (True, user_id) or (False, error_message)."""
    try:
        with get_connection() as conn:
            _create_user_internal(conn, username=username, email=email,
                                  password=password, phone=phone, role=role)
            cur = conn.execute("SELECT id FROM users WHERE username=?", (username,))
            return True, cur.fetchone()["id"]
    except sqlite3.IntegrityError as e:
        if "username" in str(e).lower():
            return False, "Username already taken."
        if "email" in str(e).lower():
            return False, "Email already registered."
        return False, str(e)


def login_user(username, password):
    """Returns (True, user_row) or (False, error_message)."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE username=?", (username,)
        ).fetchone()

        if not row:
            _log_attempt(conn, username, success=False)
            return False, "Invalid username or password."

        # Check lock
        if row["is_locked"]:
            if row["lock_until"] and datetime.fromisoformat(row["lock_until"]) > datetime.now():
                remaining = (datetime.fromisoformat(row["lock_until"]) - datetime.now())
                mins = int(remaining.total_seconds() // 60) + 1
                return False, f"Account locked. Try again in {mins} minute(s)."
            else:
                # Unlock
                conn.execute(
                    "UPDATE users SET is_locked=0, lock_until=NULL WHERE id=?",
                    (row["id"],)
                )

        expected = _hash_password(password, row["salt"])
        if expected != row["password_hash"]:
            _log_attempt(conn, username, success=False)
            recent = _recent_failures(conn, username)
            if recent >= MAX_LOGIN_ATTEMPTS:
                until = (datetime.now() + timedelta(minutes=LOCKOUT_MINUTES)).isoformat(timespec="seconds")
                conn.execute(
                    "UPDATE users SET is_locked=1, lock_until=? WHERE username=?",
                    (until, username)
                )
                return False, f"Too many failed attempts. Account locked for {LOCKOUT_MINUTES} minutes."
            return False, f"Invalid username or password. ({MAX_LOGIN_ATTEMPTS - recent} attempt(s) remaining)"

        _log_attempt(conn, username, success=True)
        return True, dict(row)


def _log_attempt(conn, username, success):
    conn.execute(
        "INSERT INTO login_attempts (username, attempted_at, success) VALUES (?,?,?)",
        (username, datetime.now().isoformat(timespec="seconds"), int(success))
    )


def _recent_failures(conn, username):
    since = (datetime.now() - timedelta(minutes=LOCKOUT_MINUTES)).isoformat(timespec="seconds")
    cur = conn.execute(
        "SELECT COUNT(*) FROM login_attempts WHERE username=? AND success=0 AND attempted_at>?",
        (username, since)
    )
    return cur.fetchone()[0]


# ─────────────────────────────────────────────
# CRUD
# ─────────────────────────────────────────────

def get_user_by_id(user_id):
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        return dict(row) if row else None


def get_user_by_username(username):
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
        return dict(row) if row else None


def update_user(user_id, *, username=None, email=None, phone=None, role=None):
    """Returns (True, None) or (False, error_message)."""
    fields, values = [], []
    if username is not None:
        fields.append("username=?"); values.append(username)
    if email is not None:
        fields.append("email=?"); values.append(email)
    if phone is not None:
        fields.append("phone=?"); values.append(phone)
    if role is not None:
        fields.append("role=?"); values.append(role)
    if not fields:
        return False, "Nothing to update."
    values.append(user_id)
    try:
        with get_connection() as conn:
            conn.execute(f"UPDATE users SET {', '.join(fields)} WHERE id=?", values)
        return True, None
    except sqlite3.IntegrityError as e:
        return False, str(e)


def change_password(user_id, new_password):
    salt = _make_salt()
    pw_hash = _hash_password(new_password, salt)
    with get_connection() as conn:
        conn.execute(
            "UPDATE users SET password_hash=?, salt=? WHERE id=?",
            (pw_hash, salt, user_id)
        )
    return True, None


def delete_user(user_id):
    with get_connection() as conn:
        conn.execute("DELETE FROM users WHERE id=?", (user_id,))
    return True, None


# ─────────────────────────────────────────────
# Admin queries
# ─────────────────────────────────────────────

def get_all_users():
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT id,username,email,phone,role,is_locked,created_at FROM users ORDER BY id"
        ).fetchall()
        return [dict(r) for r in rows]


def search_users(query):
    like = f"%{query}%"
    with get_connection() as conn:
        rows = conn.execute(
            """SELECT id,username,email,phone,role,is_locked,created_at
               FROM users
               WHERE username LIKE ? OR email LIKE ?
               ORDER BY username""",
            (like, like)
        ).fetchall()
        return [dict(r) for r in rows]


def filter_by_role(role):
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT id,username,email,phone,role,is_locked,created_at FROM users WHERE role=? ORDER BY username",
            (role,)
        ).fetchall()
        return [dict(r) for r in rows]


def unlock_user(user_id):
    with get_connection() as conn:
        conn.execute("UPDATE users SET is_locked=0, lock_until=NULL WHERE id=?", (user_id,))


# ─────────────────────────────────────────────
# Password reset (forgot-password flow)
# ─────────────────────────────────────────────

def create_reset_token(email):
    with get_connection() as conn:
        row = conn.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()
        if not row:
            return None, "No account with that email."
        token = secrets.token_urlsafe(32)
        expires = (datetime.now() + timedelta(hours=1)).isoformat(timespec="seconds")
        conn.execute(
            "INSERT INTO password_reset_tokens (user_id,token,expires_at) VALUES (?,?,?)",
            (row["id"], token, expires)
        )
        return token, None


def reset_password_with_token(token, new_password):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM password_reset_tokens WHERE token=? AND used=0",
            (token,)
        ).fetchone()
        if not row:
            return False, "Invalid or already-used token."
        if datetime.fromisoformat(row["expires_at"]) < datetime.now():
            return False, "Token has expired."
        ok, err = change_password(row["user_id"], new_password)
        if not ok:
            return False, err
        conn.execute("UPDATE password_reset_tokens SET used=1 WHERE id=?", (row["id"],))
        return True, None


# ─────────────────────────────────────────────
# Export
# ─────────────────────────────────────────────

def export_users_csv(filepath="users_export.csv"):
    users = get_all_users()
    if not users:
        return False, "No users to export."
    with open(filepath, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=users[0].keys())
        writer.writeheader()
        writer.writerows(users)
    return True, filepath
