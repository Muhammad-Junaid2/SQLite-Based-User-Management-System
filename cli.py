"""
cli.py — Full-featured CLI for the User Management System.
Run with:  python cli.py
"""

import getpass
import os
import sys

import database as db
import validators as val

# ─────────────────────────────────────────────
# Styling helpers
# ─────────────────────────────────────────────

W  = "\033[0m"
B  = "\033[1m"
R  = "\033[91m"
G  = "\033[92m"
Y  = "\033[93m"
C  = "\033[96m"
M  = "\033[95m"

def clr():
    os.system("cls" if os.name == "nt" else "clear")

def banner():
    print(f"""{C}{B}
╔══════════════════════════════════════════════╗
║      🔐  USER MANAGEMENT SYSTEM  🔐          ║
║          SQLite · Python · Secure            ║
╚══════════════════════════════════════════════╝{W}
""")

def ok(msg):  print(f"{G}  ✔  {msg}{W}")
def err(msg): print(f"{R}  ✖  {msg}{W}")
def info(msg):print(f"{C}  ℹ  {msg}{W}")
def warn(msg):print(f"{Y}  ⚠  {msg}{W}")
def sep():    print(f"{C}{'─'*48}{W}")

def prompt(label, hidden=False):
    try:
        if hidden:
            return getpass.getpass(f"  {B}{label}:{W} ")
        return input(f"  {B}{label}:{W} ").strip()
    except (KeyboardInterrupt, EOFError):
        print(); sys.exit(0)

def menu(title, options):
    """Display numbered menu, return chosen index (1-based)."""
    sep()
    print(f"{B}{M}  {title}{W}")
    sep()
    for i, opt in enumerate(options, 1):
        print(f"  {Y}{i}{W}. {opt}")
    sep()
    while True:
        choice = prompt("Choice")
        if choice.isdigit() and 1 <= int(choice) <= len(options):
            return int(choice)
        err("Please enter a valid option number.")

def table(rows, cols):
    """Print a simple aligned table."""
    if not rows:
        warn("No records found.")
        return
    widths = {c: max(len(str(c)), max(len(str(r.get(c, ""))) for r in rows)) for c in cols}
    fmt = "  " + "  ".join(f"{{:<{widths[c]}}}" for c in cols)
    header = fmt.format(*[c.upper() for c in cols])
    print(f"{B}{C}{header}{W}")
    print(f"{C}  {'  '.join('─'*widths[c] for c in cols)}{W}")
    for r in rows:
        print(fmt.format(*[str(r.get(c, "")) for c in cols]))


# ─────────────────────────────────────────────
# Session state
# ─────────────────────────────────────────────

SESSION = {"user": None}   # {"user": user_dict | None}

def current_user():
    return SESSION["user"]

def is_admin():
    u = current_user()
    return u and u.get("role") == "Admin"


# ─────────────────────────────────────────────
# Auth flows
# ─────────────────────────────────────────────

def flow_register():
    clr(); banner()
    print(f"{B}  ── Register New Account ──{W}\n")

    username = prompt("Username")
    ok_, val_ = val.validate_username(username)
    if not ok_: err(val_); return

    email = prompt("Email")
    ok_, val_ = val.validate_email(email)
    if not ok_: err(val_); return

    phone = prompt("Phone (optional)")
    ok_, val_ = val.validate_phone(phone)
    if not ok_: err(val_); return

    pw = prompt("Password", hidden=True)
    ok_, val_ = val.validate_password(pw)
    if not ok_: err(val_); return

    pw2 = prompt("Confirm Password", hidden=True)
    if pw != pw2: err("Passwords do not match."); return

    success, result = db.register_user(username, email, pw, phone)
    if success:
        ok(f"Account created! Your ID is #{result}. You can now login.")
    else:
        err(result)


def flow_login():
    clr(); banner()
    print(f"{B}  ── Login ──{W}\n")
    username = prompt("Username")
    password = prompt("Password", hidden=True)
    success, result = db.login_user(username, password)
    if success:
        SESSION["user"] = result
        ok(f"Welcome back, {result['username']}! Role: {result['role']}")
    else:
        err(result)


def flow_logout():
    name = current_user()["username"]
    SESSION["user"] = None
    ok(f"Logged out, {name}. Goodbye!")


def flow_forgot_password():
    clr(); banner()
    print(f"{B}  ── Forgot Password ──{W}\n")
    email = prompt("Registered Email")
    token, err_msg = db.create_reset_token(email)
    if err_msg:
        err(err_msg)
        return

    info("A reset token has been generated (simulated email delivery).")
    print(f"\n  {Y}Your reset token:{W} {B}{token}{W}\n")
    info("Enter the token below to set a new password.")

    entered = prompt("Reset Token")
    if entered != token:
        err("Token mismatch.")
        return

    new_pw = prompt("New Password", hidden=True)
    ok_, val_ = val.validate_password(new_pw)
    if not ok_: err(val_); return

    pw2 = prompt("Confirm New Password", hidden=True)
    if new_pw != pw2: err("Passwords do not match."); return

    success, err_msg = db.reset_password_with_token(token, new_pw)
    if success:
        ok("Password reset successfully. Please log in.")
    else:
        err(err_msg)


# ─────────────────────────────────────────────
# User-level flows
# ─────────────────────────────────────────────

def flow_view_profile():
    u = db.get_user_by_id(current_user()["id"])
    clr(); banner()
    print(f"{B}  ── My Profile ──{W}\n")
    fields = [("ID", u["id"]), ("Username", u["username"]),
              ("Email", u["email"]), ("Phone", u["phone"] or "—"),
              ("Role", u["role"]), ("Member Since", u["created_at"]),
              ("Account Locked", "Yes" if u["is_locked"] else "No")]
    for label, value in fields:
        print(f"  {C}{label:<16}{W}{value}")


def flow_update_profile():
    clr(); banner()
    print(f"{B}  ── Update Profile ──{W}\n")
    info("Leave blank to keep current value.")

    u = current_user()
    updates = {}

    new_name = prompt(f"New Username [{u['username']}]")
    if new_name:
        ok_, val_ = val.validate_username(new_name)
        if not ok_: err(val_); return
        updates["username"] = val_

    new_email = prompt(f"New Email [{u['email']}]")
    if new_email:
        ok_, val_ = val.validate_email(new_email)
        if not ok_: err(val_); return
        updates["email"] = val_

    new_phone = prompt(f"New Phone [{u.get('phone') or '—'}]")
    if new_phone:
        ok_, val_ = val.validate_phone(new_phone)
        if not ok_: err(val_); return
        updates["phone"] = val_

    if not updates:
        info("No changes made."); return

    success, err_msg = db.update_user(u["id"], **updates)
    if success:
        SESSION["user"].update(updates)
        ok("Profile updated successfully.")
    else:
        err(err_msg)


def flow_change_password():
    clr(); banner()
    print(f"{B}  ── Change Password ──{W}\n")

    old_pw = prompt("Current Password", hidden=True)
    # Re-authenticate
    _, result = db.login_user(current_user()["username"], old_pw)
    if not isinstance(result, dict):
        err(result); return

    new_pw = prompt("New Password", hidden=True)
    ok_, val_ = val.validate_password(new_pw)
    if not ok_: err(val_); return

    pw2 = prompt("Confirm New Password", hidden=True)
    if new_pw != pw2: err("Passwords do not match."); return

    db.change_password(current_user()["id"], new_pw)
    ok("Password changed successfully.")


def flow_delete_own_account():
    clr(); banner()
    print(f"{R}{B}  ── Delete Account ──{W}\n")
    warn("This action is IRREVERSIBLE. All your data will be deleted.")
    confirm = prompt("Type your username to confirm")
    if confirm != current_user()["username"]:
        err("Confirmation did not match. Aborting."); return
    db.delete_user(current_user()["id"])
    SESSION["user"] = None
    ok("Account deleted. You have been logged out.")


# ─────────────────────────────────────────────
# Admin-level flows
# ─────────────────────────────────────────────

def flow_admin_all_users():
    clr(); banner()
    print(f"{B}  ── All Users ──{W}\n")
    users = db.get_all_users()
    table(users, ["id", "username", "email", "phone", "role", "is_locked", "created_at"])
    info(f"Total: {len(users)} user(s).")


def flow_admin_search():
    clr(); banner()
    print(f"{B}  ── Search Users ──{W}\n")
    q = prompt("Search by username or email")
    users = db.search_users(q)
    table(users, ["id", "username", "email", "phone", "role", "created_at"])


def flow_admin_filter_role():
    clr(); banner()
    choice = menu("Filter by Role", ["Admin", "User", "Back"])
    if choice == 3: return
    role = ["Admin", "User"][choice - 1]
    users = db.filter_by_role(role)
    print()
    table(users, ["id", "username", "email", "phone", "created_at"])
    info(f"Found {len(users)} {role}(s).")


def flow_admin_delete_user():
    clr(); banner()
    print(f"{B}  ── Delete User (Admin) ──{W}\n")
    user_id = prompt("User ID to delete")
    if not user_id.isdigit():
        err("Invalid ID."); return
    uid = int(user_id)
    if uid == current_user()["id"]:
        err("You cannot delete your own admin account from here. Use 'Delete My Account'."); return
    u = db.get_user_by_id(uid)
    if not u:
        err("User not found."); return
    warn(f"About to delete: {u['username']} ({u['email']})")
    confirm = prompt("Type DELETE to confirm")
    if confirm != "DELETE":
        err("Aborted."); return
    db.delete_user(uid)
    ok(f"User #{uid} deleted.")


def flow_admin_unlock_user():
    clr(); banner()
    print(f"{B}  ── Unlock Account ──{W}\n")
    user_id = prompt("User ID to unlock")
    if not user_id.isdigit(): err("Invalid ID."); return
    db.unlock_user(int(user_id))
    ok(f"User #{user_id} unlocked.")


def flow_admin_promote():
    clr(); banner()
    print(f"{B}  ── Change User Role ──{W}\n")
    user_id = prompt("User ID")
    if not user_id.isdigit(): err("Invalid ID."); return
    u = db.get_user_by_id(int(user_id))
    if not u: err("User not found."); return
    info(f"{u['username']} is currently: {u['role']}")
    new_role = "Admin" if u["role"] == "User" else "User"
    confirm = prompt(f"Change role to '{new_role}'? (y/n)")
    if confirm.lower() != "y": info("Cancelled."); return
    db.update_user(int(user_id), role=new_role)
    ok(f"Role updated to {new_role}.")


def flow_admin_export():
    clr(); banner()
    print(f"{B}  ── Export Users to CSV ──{W}\n")
    path = prompt("Output filename [users_export.csv]") or "users_export.csv"
    success, result = db.export_users_csv(path)
    if success:
        ok(f"Exported to: {result}")
    else:
        err(result)


# ─────────────────────────────────────────────
# Menus
# ─────────────────────────────────────────────

def main_menu_guest():
    while True:
        clr(); banner()
        choice = menu("Main Menu", [
            "Register",
            "Login",
            "Forgot Password",
            "Exit",
        ])
        if choice == 1: flow_register()
        elif choice == 2:
            flow_login()
            if current_user():
                main_menu_user()
        elif choice == 3: flow_forgot_password()
        elif choice == 4:
            print(f"\n{G}  Goodbye!{W}\n")
            sys.exit(0)
        input(f"\n  {Y}Press Enter to continue…{W}")


def main_menu_user():
    while current_user():
        clr(); banner()
        u = current_user()
        print(f"  Logged in as {G}{B}{u['username']}{W} ({u['role']})\n")

        options = [
            "View Profile",
            "Update Profile",
            "Change Password",
            "Delete My Account",
        ]
        if is_admin():
            options.append("Admin Panel")
        options.append("Logout")

        choice = menu("User Menu", options)

        if choice == 1:   flow_view_profile()
        elif choice == 2: flow_update_profile()
        elif choice == 3: flow_change_password()
        elif choice == 4:
            flow_delete_own_account()
            if not current_user():
                break
        elif is_admin() and choice == 5: admin_panel()
        elif (is_admin() and choice == 6) or (not is_admin() and choice == 5):
            flow_logout(); break

        if current_user():
            input(f"\n  {Y}Press Enter to continue…{W}")


def admin_panel():
    while True:
        clr(); banner()
        print(f"  {M}{B}  ── Admin Panel ──{W}\n")
        choice = menu("Admin Options", [
            "View All Users",
            "Search Users",
            "Filter by Role",
            "Delete a User",
            "Unlock a User",
            "Change User Role",
            "Export Users to CSV",
            "Back",
        ])
        if choice == 1:   flow_admin_all_users()
        elif choice == 2: flow_admin_search()
        elif choice == 3: flow_admin_filter_role(); continue
        elif choice == 4: flow_admin_delete_user()
        elif choice == 5: flow_admin_unlock_user()
        elif choice == 6: flow_admin_promote()
        elif choice == 7: flow_admin_export()
        elif choice == 8: return

        input(f"\n  {Y}Press Enter to continue…{W}")


# ─────────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────────

if __name__ == "__main__":
    db.init_db()
    main_menu_guest()
