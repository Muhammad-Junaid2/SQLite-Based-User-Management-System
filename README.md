# 🔐 User Management System
### SQLite · Python · Secure · Full-Stack CLI + GUI

A professional, production-grade user management system built in Python with SQLite, featuring a full CLI interface and a dark-themed Tkinter GUI. Covers complete CRUD operations, hashed authentication, role-based access control, login lockout, password reset, and CSV export.

---

## 📁 Project Structure

```
user_management_system/
├── database.py       # Data-access layer (all SQL lives here)
├── validators.py     # Input validation utilities
├── cli.py            # Full-featured CLI application
├── gui.py            # Tkinter GUI application
├── README.md         # This file
└── user_management.db  # SQLite database (auto-created on first run)
```

---

## ⚙️ Requirements

- Python 3.8+
- Standard library only (`sqlite3`, `tkinter`, `hashlib`, `csv`, `getpass`, `secrets`)
- No third-party packages required

---

## 🚀 Setup & Run

### Clone / Download
```bash
git clone https://github.com/your-username/user-management-system.git
cd user_management_system
```

### Run CLI
```bash
python cli.py
```

### Run GUI
```bash
python gui.py
```

> The SQLite database (`user_management.db`) is created automatically on first run.  
> A default **Admin** account is also seeded automatically:
> 
> | Field    | Value          |
> |----------|----------------|
> | Username | `admin`        |
> | Password | `Admin@1234`   |
> | Role     | Admin          |

---

## ✨ Features

### 🔐 Authentication
| Feature | Details |
|---|---|
| Registration | Username, email, phone, password with full validation |
| Login | SHA-256 password hashing with per-user salt |
| Password Hashing | `hashlib.sha256` + `secrets.token_hex` salt — never plain-text |
| Login Lockout | Locks account after 5 failed attempts for 15 minutes |
| Forgot Password | Token-based reset flow (simulated email delivery) |
| Session Tracking | In-memory session dict tracks current logged-in user |

### 👤 User CRUD
| Operation | Description |
|---|---|
| Create | Register a new user with validated fields |
| Read | View own profile (all fields) |
| Update | Change username, email, phone |
| Delete | Permanently remove own account with confirmation |
| Change Password | Re-authenticate, then set new password |

### 🛡️ Admin Panel
| Feature | Description |
|---|---|
| View All Users | Paginated table of all registered users |
| Search Users | Filter by partial username or email match |
| Filter by Role | Show only Admins or only Users |
| Delete Any User | Admin-level delete with confirmation guard |
| Unlock Accounts | Manually unlock locked-out accounts |
| Promote/Demote | Toggle any user's role between Admin and User |
| Export CSV | Dump full user table to `users_export.csv` |

### 🔒 Security
- Parameterized queries throughout — **no SQL injection possible**
- Passwords stored as `sha256(salt + password)` — **never plain-text**
- Per-user random salt via `secrets.token_hex(16)`
- Login attempt logging with timestamps in `login_attempts` table
- Account lockout with configurable threshold and cooldown
- Password strength enforcement (length, upper, lower, digit, special char)
- Token-based password reset with 1-hour expiry and single-use enforcement
- Role-based access control (RBAC) — Admin features hidden from regular users

---

## 🗄️ Database Schema

### `users`
| Column | Type | Notes |
|---|---|---|
| id | INTEGER PK | Auto-increment |
| username | TEXT | Unique, case-insensitive |
| email | TEXT | Unique, case-insensitive |
| password_hash | TEXT | SHA-256 hash |
| salt | TEXT | 16-byte hex random salt |
| phone | TEXT | Optional |
| role | TEXT | `Admin` or `User` |
| is_locked | INTEGER | 0 = active, 1 = locked |
| lock_until | TEXT | ISO timestamp or NULL |
| created_at | TEXT | ISO timestamp |

### `login_attempts`
| Column | Type | Notes |
|---|---|---|
| id | INTEGER PK | Auto-increment |
| username | TEXT | Attempted username |
| attempted_at | TEXT | ISO timestamp |
| success | INTEGER | 0 = fail, 1 = success |

### `password_reset_tokens`
| Column | Type | Notes |
|---|---|---|
| id | INTEGER PK | Auto-increment |
| user_id | INTEGER FK | References users(id) |
| token | TEXT | URL-safe random token |
| expires_at | TEXT | 1 hour from creation |
| used | INTEGER | 0 = unused, 1 = used |

---

## 🖥️ CLI Usage

```
╔══════════════════════════════════════════════╗
║      🔐  USER MANAGEMENT SYSTEM  🔐          ║
║          SQLite · Python · Secure            ║
╚══════════════════════════════════════════════╝

Main Menu:
  1. Register
  2. Login
  3. Forgot Password
  4. Exit
```

After login, the menu expands based on your role:
- Regular users see: View Profile, Update Profile, Change Password, Delete Account
- Admins also see: Admin Panel (with all administrative operations)

---

## 🖱️ GUI Usage

The Tkinter GUI (`gui.py`) provides the same feature set in a dark-themed window:

- **Left sidebar** — Navigation panel with user info chip
- **Login/Register tabs** — Switch between auth modes
- **Profile page** — View all account fields
- **Update Profile** — Inline editable fields
- **Admin Panel** — Sortable user table with Delete / Unlock / Role-change buttons
- **Search** — Live search with Enter key support

---

## 📤 CSV Export

Running **Export CSV** from the Admin Panel (CLI or GUI) generates `users_export.csv` in the current directory. The file contains all non-sensitive user fields (passwords and salts are never exported).

---

## 🔧 Configuration

Edit the top of `database.py` to adjust:

```python
DB_PATH           = "user_management.db"   # Database file path
MAX_LOGIN_ATTEMPTS = 5                      # Attempts before lockout
LOCKOUT_MINUTES    = 15                     # Lockout duration
```

---

## 📌 Security Notes

1. **This system uses SHA-256 with a salt.** For production systems handling real user data, use `bcrypt` or `argon2` for password hashing — they are deliberately slow and GPU-resistant.
2. The forgot-password flow **simulates** email delivery by displaying the token on-screen. In production, integrate an SMTP library or a transactional email API.
3. The database file is local. In production, use a server-based RDBMS (PostgreSQL, MySQL) and enforce TLS connections.

---

## 📄 License

MIT License — free to use, modify, and distribute.
# SQLite-Based-User-Management-System
