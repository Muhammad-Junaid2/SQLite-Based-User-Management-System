"""
gui.py — Tkinter GUI for the User Management System.
Run with:  python gui.py
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import threading

import database as db
import validators as val

# ─────────────────────────────────────────────
# Design tokens
# ─────────────────────────────────────────────

COLORS = {
    "bg":       "#0f1117",
    "panel":    "#1a1d27",
    "card":     "#242736",
    "border":   "#2e3248",
    "accent":   "#6c63ff",
    "accent2":  "#00d4aa",
    "danger":   "#ff4d6d",
    "warning":  "#ffd166",
    "text":     "#e8eaf6",
    "subtext":  "#8b90ab",
    "input_bg": "#1e2130",
    "hover":    "#7c74ff",
    "success":  "#06d6a0",
}

FONTS = {
    "title":   ("Consolas", 20, "bold"),
    "heading": ("Consolas", 13, "bold"),
    "body":    ("Consolas", 10),
    "small":   ("Consolas", 9),
    "label":   ("Consolas", 10, "bold"),
    "btn":     ("Consolas", 10, "bold"),
    "mono":    ("Courier New", 10),
}

SESSION = {"user": None}

# ─────────────────────────────────────────────
# Reusable widgets
# ─────────────────────────────────────────────

def styled_btn(parent, text, command, color=None, fg=None, width=None, **kw):
    bg = color or COLORS["accent"]
    fg = fg or COLORS["text"]
    btn = tk.Button(parent, text=text, command=command, bg=bg, fg=fg,
                    font=FONTS["btn"], relief="flat", cursor="hand2",
                    padx=14, pady=6, bd=0, activebackground=COLORS["hover"],
                    activeforeground=COLORS["text"], **kw)
    if width:
        btn.config(width=width)
    def on_enter(e): btn.config(bg=COLORS["hover"] if bg == COLORS["accent"] else bg)
    def on_leave(e): btn.config(bg=bg)
    btn.bind("<Enter>", on_enter)
    btn.bind("<Leave>", on_leave)
    return btn


def styled_entry(parent, show=None, width=30):
    e = tk.Entry(parent, bg=COLORS["input_bg"], fg=COLORS["text"],
                 insertbackground=COLORS["text"], relief="flat",
                 font=FONTS["body"], width=width, bd=0)
    if show:
        e.config(show=show)
    e.config(highlightthickness=1, highlightbackground=COLORS["border"],
             highlightcolor=COLORS["accent"])
    return e


def lbl(parent, text, size="body", color=None, **kw):
    return tk.Label(parent, text=text, bg=kw.pop("bg", COLORS["panel"]),
                    fg=color or COLORS["text"], font=FONTS[size], **kw)


def field_row(parent, label_text, show=None, width=28, bg=None):
    bg = bg or COLORS["panel"]
    row = tk.Frame(parent, bg=bg)
    tk.Label(row, text=label_text, bg=bg, fg=COLORS["subtext"],
             font=FONTS["label"], width=16, anchor="w").pack(side="left")
    entry = styled_entry(row, show=show, width=width)
    entry.pack(side="left", padx=(4, 0))
    return row, entry


# ─────────────────────────────────────────────
# Treeview helper
# ─────────────────────────────────────────────

def build_tree(parent, columns, height=14):
    style = ttk.Style()
    style.theme_use("clam")
    style.configure("Custom.Treeview",
                    background=COLORS["card"], foreground=COLORS["text"],
                    fieldbackground=COLORS["card"], rowheight=26,
                    font=FONTS["body"])
    style.configure("Custom.Treeview.Heading",
                    background=COLORS["border"], foreground=COLORS["accent"],
                    font=FONTS["label"], relief="flat")
    style.map("Custom.Treeview", background=[("selected", COLORS["accent"])])

    frame = tk.Frame(parent, bg=COLORS["bg"])
    tree = ttk.Treeview(frame, columns=columns, show="headings",
                        style="Custom.Treeview", height=height)
    sb = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=sb.set)
    tree.pack(side="left", fill="both", expand=True)
    sb.pack(side="right", fill="y")
    for col in columns:
        tree.heading(col, text=col.upper())
        tree.column(col, anchor="w", width=max(100, len(col) * 10 + 20))
    return frame, tree


def populate_tree(tree, rows, columns):
    tree.delete(*tree.get_children())
    for r in rows:
        tree.insert("", "end", values=[r.get(c, "") for c in columns])


# ─────────────────────────────────────────────
# Notification bar
# ─────────────────────────────────────────────

class NotifBar(tk.Label):
    def __init__(self, parent):
        super().__init__(parent, text="", bg=COLORS["bg"],
                         fg=COLORS["text"], font=FONTS["small"],
                         anchor="w", padx=10)
        self._after_id = None

    def show(self, msg, kind="info"):
        colors = {"ok": COLORS["success"], "err": COLORS["danger"],
                  "warn": COLORS["warning"], "info": COLORS["subtext"]}
        self.config(text=f"  {'✔' if kind=='ok' else '✖' if kind=='err' else 'ℹ'}  {msg}",
                    fg=colors.get(kind, COLORS["text"]))
        if self._after_id:
            self.after_cancel(self._after_id)
        self._after_id = self.after(4000, lambda: self.config(text=""))


# ─────────────────────────────────────────────
# Login / Register frame
# ─────────────────────────────────────────────

class AuthFrame(tk.Frame):
    def __init__(self, master, on_login):
        super().__init__(master, bg=COLORS["bg"])
        self.on_login = on_login
        self._build()

    def _build(self):
        # Left decorative panel
        left = tk.Frame(self, bg=COLORS["accent"], width=8)
        left.pack(side="left", fill="y")

        # Content
        content = tk.Frame(self, bg=COLORS["bg"])
        content.pack(side="left", fill="both", expand=True)

        # Header
        hdr = tk.Frame(content, bg=COLORS["bg"])
        hdr.pack(fill="x", padx=40, pady=(40, 10))
        tk.Label(hdr, text="🔐 USER MGMT", bg=COLORS["bg"],
                 fg=COLORS["accent"], font=FONTS["title"]).pack(anchor="w")
        tk.Label(hdr, text="Secure · SQLite · Python",
                 bg=COLORS["bg"], fg=COLORS["subtext"],
                 font=FONTS["small"]).pack(anchor="w")

        # Tab bar
        self.tab_var = tk.StringVar(value="login")
        tabs = tk.Frame(content, bg=COLORS["bg"])
        tabs.pack(fill="x", padx=40, pady=(20, 0))
        for val_t, lbl_t in [("login", "LOGIN"), ("register", "REGISTER"), ("forgot", "FORGOT PASSWORD")]:
            tk.Radiobutton(tabs, text=lbl_t, variable=self.tab_var, value=val_t,
                           command=self._switch_tab, bg=COLORS["bg"],
                           fg=COLORS["subtext"], selectcolor=COLORS["bg"],
                           activebackground=COLORS["bg"], activeforeground=COLORS["accent"],
                           font=FONTS["label"], indicatoron=False, relief="flat",
                           padx=12, pady=6, bd=0,
                           cursor="hand2").pack(side="left")

        # Separator
        tk.Frame(content, bg=COLORS["border"], height=1).pack(fill="x", padx=40)

        # Forms container
        self.forms = tk.Frame(content, bg=COLORS["bg"])
        self.forms.pack(fill="both", expand=True, padx=40, pady=20)

        self.notif = NotifBar(content)
        self.notif.pack(fill="x", padx=40, pady=(0, 10))

        self._build_login()
        self._build_register()
        self._build_forgot()
        self._switch_tab()

    def _build_login(self):
        f = tk.Frame(self.forms, bg=COLORS["bg"])
        r1, self.l_user = field_row(f, "Username", bg=COLORS["bg"])
        r1.pack(fill="x", pady=6)
        r2, self.l_pw = field_row(f, "Password", show="•", bg=COLORS["bg"])
        r2.pack(fill="x", pady=6)
        styled_btn(f, "  LOGIN  ", self._do_login).pack(pady=14, anchor="w")
        self.login_form = f

    def _build_register(self):
        f = tk.Frame(self.forms, bg=COLORS["bg"])
        rows_data = [
            ("Username", False, "r_user"),
            ("Email", False, "r_email"),
            ("Phone", False, "r_phone"),
            ("Password", True, "r_pw"),
            ("Confirm Pw", True, "r_pw2"),
        ]
        for label, hidden, attr in rows_data:
            row, entry = field_row(f, label, show="•" if hidden else None, bg=COLORS["bg"])
            row.pack(fill="x", pady=4)
            setattr(self, attr, entry)
        styled_btn(f, "  REGISTER  ", self._do_register,
                   color=COLORS["accent2"]).pack(pady=14, anchor="w")
        self.reg_form = f

    def _build_forgot(self):
        f = tk.Frame(self.forms, bg=COLORS["bg"])
        r1, self.fg_email = field_row(f, "Registered Email", bg=COLORS["bg"])
        r1.pack(fill="x", pady=6)
        styled_btn(f, "  SEND TOKEN  ", self._do_send_token,
                   color=COLORS["warning"], fg=COLORS["bg"]).pack(pady=6, anchor="w")

        tk.Frame(f, bg=COLORS["border"], height=1).pack(fill="x", pady=10)
        lbl(f, "Enter reset token:", bg=COLORS["bg"], color=COLORS["subtext"],
            size="small").pack(anchor="w")
        r2, self.fg_token = field_row(f, "Token", bg=COLORS["bg"])
        r2.pack(fill="x", pady=4)
        r3, self.fg_pw = field_row(f, "New Password", show="•", bg=COLORS["bg"])
        r3.pack(fill="x", pady=4)
        r4, self.fg_pw2 = field_row(f, "Confirm Pw", show="•", bg=COLORS["bg"])
        r4.pack(fill="x", pady=4)
        self._reset_token_cache = None
        styled_btn(f, "  RESET PASSWORD  ", self._do_reset,
                   color=COLORS["danger"]).pack(pady=10, anchor="w")
        self.forgot_form = f

    def _switch_tab(self):
        for w in self.forms.winfo_children():
            w.pack_forget()
        t = self.tab_var.get()
        if t == "login":    self.login_form.pack(fill="both", expand=True)
        elif t == "register": self.reg_form.pack(fill="both", expand=True)
        else:               self.forgot_form.pack(fill="both", expand=True)

    # ── Actions ──

    def _do_login(self):
        success, result = db.login_user(self.l_user.get().strip(),
                                        self.l_pw.get())
        if success:
            SESSION["user"] = result
            self.on_login()
        else:
            self.notif.show(result, "err")

    def _do_register(self):
        uname = self.r_user.get().strip()
        email = self.r_email.get().strip()
        phone = self.r_phone.get().strip()
        pw    = self.r_pw.get()
        pw2   = self.r_pw2.get()

        for fn, v in [(val.validate_username, uname),
                      (val.validate_email, email),
                      (val.validate_phone, phone),
                      (val.validate_password, pw)]:
            ok_, msg = fn(v)
            if not ok_: self.notif.show(msg, "err"); return

        if pw != pw2: self.notif.show("Passwords do not match.", "err"); return

        success, result = db.register_user(uname, email, pw, phone)
        if success:
            self.notif.show(f"Account created! ID #{result}. You can now login.", "ok")
            self.tab_var.set("login"); self._switch_tab()
        else:
            self.notif.show(result, "err")

    def _do_send_token(self):
        token, err_msg = db.create_reset_token(self.fg_email.get().strip())
        if err_msg:
            self.notif.show(err_msg, "err")
        else:
            self._reset_token_cache = token
            self.notif.show(f"Token generated (simulated): {token[:12]}…  (pre-filled)", "warn")
            self.fg_token.delete(0, "end")
            self.fg_token.insert(0, token)

    def _do_reset(self):
        token = self.fg_token.get().strip()
        pw    = self.fg_pw.get()
        pw2   = self.fg_pw2.get()
        if pw != pw2: self.notif.show("Passwords do not match.", "err"); return
        ok_, msg = val.validate_password(pw)
        if not ok_: self.notif.show(msg, "err"); return
        success, err_msg = db.reset_password_with_token(token, pw)
        if success:
            self.notif.show("Password reset! Please login.", "ok")
            self.tab_var.set("login"); self._switch_tab()
        else:
            self.notif.show(err_msg, "err")


# ─────────────────────────────────────────────
# Main App Frame (after login)
# ─────────────────────────────────────────────

class AppFrame(tk.Frame):
    def __init__(self, master, on_logout):
        super().__init__(master, bg=COLORS["bg"])
        self.on_logout = on_logout
        self._build()

    def _build(self):
        # Sidebar
        self.sidebar = tk.Frame(self, bg=COLORS["panel"], width=180)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        # Content area
        self.content = tk.Frame(self, bg=COLORS["bg"])
        self.content.pack(side="left", fill="both", expand=True)

        self._build_sidebar()
        self._current_page = None
        self.show_profile()

    def _build_sidebar(self):
        s = self.sidebar
        u = SESSION["user"]

        # Logo
        tk.Label(s, text="🔐 UMS", bg=COLORS["panel"],
                 fg=COLORS["accent"], font=FONTS["title"],
                 pady=20).pack(fill="x")
        tk.Frame(s, bg=COLORS["border"], height=1).pack(fill="x", padx=10)

        # User chip
        chip = tk.Frame(s, bg=COLORS["card"])
        chip.pack(fill="x", padx=10, pady=12)
        tk.Label(chip, text=u["username"][:16], bg=COLORS["card"],
                 fg=COLORS["text"], font=FONTS["label"],
                 pady=6, padx=8).pack(anchor="w")
        tk.Label(chip, text=u["role"], bg=COLORS["card"],
                 fg=COLORS["accent2"] if u["role"] == "Admin" else COLORS["subtext"],
                 font=FONTS["small"], padx=8).pack(anchor="w")

        tk.Frame(s, bg=COLORS["border"], height=1).pack(fill="x", padx=10, pady=(0, 8))

        nav_items = [
            ("👤  Profile",      self.show_profile),
            ("✏️  Update Profile", self.show_update),
            ("🔑  Change Password", self.show_change_pw),
            ("🗑️  Delete Account", self.show_delete),
        ]
        if u.get("role") == "Admin":
            nav_items += [
                ("─────────────", None),
                ("👥  All Users",    self.show_all_users),
                ("🔍  Search Users", self.show_search),
                ("📤  Export CSV",   self.do_export),
            ]
        nav_items.append(("🚪  Logout", self._do_logout))

        self._nav_btns = {}
        for label, cmd in nav_items:
            if cmd is None:
                tk.Label(s, text=label, bg=COLORS["panel"],
                         fg=COLORS["border"], font=FONTS["small"]).pack(fill="x", padx=10, pady=2)
                continue
            b = tk.Button(s, text=label, command=cmd, bg=COLORS["panel"],
                          fg=COLORS["subtext"], font=FONTS["body"],
                          relief="flat", anchor="w", padx=14, pady=7,
                          cursor="hand2", activebackground=COLORS["card"],
                          activeforeground=COLORS["text"], bd=0)
            b.pack(fill="x")
            self._nav_btns[label] = b
            b.bind("<Enter>", lambda e, b=b: b.config(fg=COLORS["text"], bg=COLORS["card"]))
            b.bind("<Leave>", lambda e, b=b, l=label: b.config(
                fg=COLORS["accent"] if getattr(self, "_active_btn", None) == l else COLORS["subtext"],
                bg=COLORS["card"] if getattr(self, "_active_btn", None) == l else COLORS["panel"]))

    def _set_active(self, label):
        self._active_btn = label
        for l, b in self._nav_btns.items():
            if l == label:
                b.config(fg=COLORS["accent"], bg=COLORS["card"])
            else:
                b.config(fg=COLORS["subtext"], bg=COLORS["panel"])

    def _clear_content(self):
        for w in self.content.winfo_children():
            w.destroy()

    def _page_header(self, title, subtitle=""):
        hdr = tk.Frame(self.content, bg=COLORS["bg"])
        hdr.pack(fill="x", padx=30, pady=(28, 10))
        tk.Label(hdr, text=title, bg=COLORS["bg"],
                 fg=COLORS["text"], font=FONTS["title"]).pack(anchor="w")
        if subtitle:
            tk.Label(hdr, text=subtitle, bg=COLORS["bg"],
                     fg=COLORS["subtext"], font=FONTS["small"]).pack(anchor="w")
        tk.Frame(self.content, bg=COLORS["border"], height=1).pack(fill="x", padx=30, pady=(0, 16))

    # ── Pages ──────────────────────────────────

    def show_profile(self):
        self._clear_content(); self._set_active("👤  Profile")
        self._page_header("My Profile", "Your account details")
        u = db.get_user_by_id(SESSION["user"]["id"])
        if not u: return

        card = tk.Frame(self.content, bg=COLORS["card"],
                        padx=24, pady=20)
        card.pack(fill="x", padx=30)

        fields = [("ID", str(u["id"])), ("Username", u["username"]),
                  ("Email", u["email"]), ("Phone", u["phone"] or "—"),
                  ("Role", u["role"]),
                  ("Status", "🔒 Locked" if u["is_locked"] else "✅ Active"),
                  ("Member Since", u["created_at"])]

        for i, (k, v) in enumerate(fields):
            row = tk.Frame(card, bg=COLORS["card"])
            row.pack(fill="x", pady=5)
            tk.Label(row, text=k, bg=COLORS["card"], fg=COLORS["subtext"],
                     font=FONTS["label"], width=16, anchor="w").pack(side="left")
            color = COLORS["accent2"] if k == "Role" and v == "Admin" else \
                    COLORS["danger"] if k == "Status" and "Locked" in v else COLORS["text"]
            tk.Label(row, text=v, bg=COLORS["card"],
                     fg=color, font=FONTS["body"]).pack(side="left")

    def show_update(self):
        self._clear_content(); self._set_active("✏️  Update Profile")
        self._page_header("Update Profile", "Change your account information")
        u = SESSION["user"]
        card = tk.Frame(self.content, bg=COLORS["card"], padx=24, pady=20)
        card.pack(fill="x", padx=30)

        notif = NotifBar(self.content)
        notif.config(bg=COLORS["bg"]); notif.pack(fill="x", padx=30, pady=6)

        entries = {}
        for label, key, default in [
            ("Username", "username", u["username"]),
            ("Email",    "email",    u["email"]),
            ("Phone",    "phone",    u.get("phone") or ""),
        ]:
            row = tk.Frame(card, bg=COLORS["card"])
            row.pack(fill="x", pady=6)
            tk.Label(row, text=label, bg=COLORS["card"], fg=COLORS["subtext"],
                     font=FONTS["label"], width=12, anchor="w").pack(side="left")
            e = styled_entry(row, width=28)
            e.insert(0, default)
            e.pack(side="left", padx=4)
            entries[key] = e

        def save():
            updates = {}
            for key, entry in entries.items():
                v = entry.get().strip()
                if key == "username" and v != u["username"]:
                    ok_, msg = val.validate_username(v)
                    if not ok_: notif.show(msg, "err"); return
                    updates[key] = msg
                elif key == "email" and v != u.get("email", ""):
                    ok_, msg = val.validate_email(v)
                    if not ok_: notif.show(msg, "err"); return
                    updates[key] = msg
                elif key == "phone":
                    ok_, msg = val.validate_phone(v)
                    if not ok_: notif.show(msg, "err"); return
                    if v != (u.get("phone") or ""): updates[key] = v

            if not updates: notif.show("No changes detected.", "warn"); return
            success, err_msg = db.update_user(u["id"], **updates)
            if success:
                SESSION["user"].update(updates)
                notif.show("Profile updated successfully!", "ok")
            else:
                notif.show(err_msg, "err")

        styled_btn(card, "  SAVE CHANGES  ", save).pack(pady=12, anchor="w")

    def show_change_pw(self):
        self._clear_content(); self._set_active("🔑  Change Password")
        self._page_header("Change Password", "Update your login credentials")
        card = tk.Frame(self.content, bg=COLORS["card"], padx=24, pady=20)
        card.pack(fill="x", padx=30)
        notif = NotifBar(self.content)
        notif.config(bg=COLORS["bg"]); notif.pack(fill="x", padx=30, pady=6)

        entries = {}
        for label, key in [("Current Password", "old"), ("New Password", "new"), ("Confirm New", "new2")]:
            row = tk.Frame(card, bg=COLORS["card"])
            row.pack(fill="x", pady=6)
            tk.Label(row, text=label, bg=COLORS["card"], fg=COLORS["subtext"],
                     font=FONTS["label"], width=16, anchor="w").pack(side="left")
            e = styled_entry(row, show="•")
            e.pack(side="left", padx=4)
            entries[key] = e

        def save():
            old, new, new2 = entries["old"].get(), entries["new"].get(), entries["new2"].get()
            _, result = db.login_user(SESSION["user"]["username"], old)
            if not isinstance(result, dict): notif.show(result, "err"); return
            ok_, msg = val.validate_password(new)
            if not ok_: notif.show(msg, "err"); return
            if new != new2: notif.show("Passwords do not match.", "err"); return
            db.change_password(SESSION["user"]["id"], new)
            notif.show("Password changed successfully!", "ok")
            for e in entries.values(): e.delete(0, "end")

        styled_btn(card, "  UPDATE PASSWORD  ", save,
                   color=COLORS["warning"], fg=COLORS["bg"]).pack(pady=12, anchor="w")

    def show_delete(self):
        self._clear_content(); self._set_active("🗑️  Delete Account")
        self._page_header("Delete Account", "⚠️  This action cannot be undone")

        card = tk.Frame(self.content, bg=COLORS["card"], padx=24, pady=20)
        card.pack(fill="x", padx=30)
        tk.Label(card, text="All your data will be permanently removed from the system.",
                 bg=COLORS["card"], fg=COLORS["danger"], font=FONTS["body"],
                 wraplength=420, justify="left").pack(anchor="w", pady=(0, 16))

        row = tk.Frame(card, bg=COLORS["card"])
        row.pack(fill="x", pady=6)
        tk.Label(row, text="Type your username to confirm:",
                 bg=COLORS["card"], fg=COLORS["subtext"],
                 font=FONTS["label"]).pack(side="left")
        confirm_entry = styled_entry(row)
        confirm_entry.pack(side="left", padx=8)

        notif = NotifBar(self.content)
        notif.config(bg=COLORS["bg"]); notif.pack(fill="x", padx=30, pady=4)

        def do_delete():
            if confirm_entry.get() != SESSION["user"]["username"]:
                notif.show("Username confirmation did not match.", "err"); return
            db.delete_user(SESSION["user"]["id"])
            SESSION["user"] = None
            self.on_logout()

        styled_btn(card, "  PERMANENTLY DELETE  ", do_delete,
                   color=COLORS["danger"]).pack(pady=12, anchor="w")

    def show_all_users(self):
        self._clear_content(); self._set_active("👥  All Users")
        self._page_header("All Users", "Complete user registry")

        filter_frame = tk.Frame(self.content, bg=COLORS["bg"])
        filter_frame.pack(fill="x", padx=30, pady=(0, 8))
        role_var = tk.StringVar(value="All")
        tk.Label(filter_frame, text="Filter:", bg=COLORS["bg"],
                 fg=COLORS["subtext"], font=FONTS["label"]).pack(side="left")
        for r in ["All", "Admin", "User"]:
            tk.Radiobutton(filter_frame, text=r, variable=role_var, value=r,
                           bg=COLORS["bg"], fg=COLORS["text"],
                           selectcolor=COLORS["card"], activebackground=COLORS["bg"],
                           font=FONTS["body"]).pack(side="left", padx=4)
        styled_btn(filter_frame, " Apply ", lambda: refresh(),
                   color=COLORS["accent"]).pack(side="left", padx=10)

        cols = ["id", "username", "email", "phone", "role", "is_locked", "created_at"]
        tree_frame, tree = build_tree(self.content, cols)
        tree_frame.pack(fill="both", expand=True, padx=30, pady=(0, 10))

        # Admin action bar
        act = tk.Frame(self.content, bg=COLORS["bg"])
        act.pack(fill="x", padx=30, pady=(0, 16))
        notif = NotifBar(self.content)
        notif.config(bg=COLORS["bg"]); notif.pack(fill="x", padx=30)

        def refresh():
            role = role_var.get()
            users = db.get_all_users() if role == "All" else db.filter_by_role(role)
            populate_tree(tree, users, cols)
            notif.show(f"{len(users)} user(s) found.", "info")

        def delete_selected():
            sel = tree.selection()
            if not sel: notif.show("Select a user first.", "warn"); return
            uid = int(tree.item(sel[0])["values"][0])
            if uid == SESSION["user"]["id"]:
                notif.show("Cannot delete your own account here.", "err"); return
            if messagebox.askyesno("Confirm Delete", f"Delete user ID #{uid}?"):
                db.delete_user(uid); refresh()
                notif.show(f"User #{uid} deleted.", "ok")

        def unlock_selected():
            sel = tree.selection()
            if not sel: notif.show("Select a user first.", "warn"); return
            uid = int(tree.item(sel[0])["values"][0])
            db.unlock_user(uid); refresh()
            notif.show(f"User #{uid} unlocked.", "ok")

        def promote_selected():
            sel = tree.selection()
            if not sel: notif.show("Select a user first.", "warn"); return
            uid = int(tree.item(sel[0])["values"][0])
            u = db.get_user_by_id(uid)
            new_role = "Admin" if u["role"] == "User" else "User"
            if messagebox.askyesno("Confirm", f"Change {u['username']} to {new_role}?"):
                db.update_user(uid, role=new_role); refresh()
                notif.show(f"Role updated to {new_role}.", "ok")

        styled_btn(act, " 🗑 Delete ", delete_selected, color=COLORS["danger"]).pack(side="left", padx=(0, 6))
        styled_btn(act, " 🔓 Unlock ", unlock_selected, color=COLORS["warning"], fg=COLORS["bg"]).pack(side="left", padx=6)
        styled_btn(act, " ⬆ Change Role ", promote_selected, color=COLORS["accent2"]).pack(side="left", padx=6)
        styled_btn(act, " ↻ Refresh ", refresh, color=COLORS["border"]).pack(side="left", padx=6)

        refresh()

    def show_search(self):
        self._clear_content(); self._set_active("🔍  Search Users")
        self._page_header("Search Users", "Find by username or email")

        search_bar = tk.Frame(self.content, bg=COLORS["bg"])
        search_bar.pack(fill="x", padx=30, pady=(0, 10))
        q_entry = styled_entry(search_bar, width=36)
        q_entry.pack(side="left")

        cols = ["id", "username", "email", "phone", "role", "created_at"]
        tree_frame, tree = build_tree(self.content, cols, height=12)
        tree_frame.pack(fill="both", expand=True, padx=30)

        notif = NotifBar(self.content)
        notif.config(bg=COLORS["bg"]); notif.pack(fill="x", padx=30, pady=4)

        def search():
            q = q_entry.get().strip()
            if not q: notif.show("Enter a search query.", "warn"); return
            results = db.search_users(q)
            populate_tree(tree, results, cols)
            notif.show(f"{len(results)} result(s).", "info")

        styled_btn(search_bar, "  SEARCH  ", search).pack(side="left", padx=8)
        q_entry.bind("<Return>", lambda e: search())

    def do_export(self):
        success, result = db.export_users_csv()
        if success:
            messagebox.showinfo("Export Complete", f"Users exported to:\n{result}")
        else:
            messagebox.showerror("Export Failed", result)

    def _do_logout(self):
        SESSION["user"] = None
        self.on_logout()


# ─────────────────────────────────────────────
# Root / Router
# ─────────────────────────────────────────────

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("User Management System")
        self.geometry("960x640")
        self.minsize(800, 560)
        self.configure(bg=COLORS["bg"])
        self._current = None
        self._show_auth()

    def _clear(self):
        for w in self.winfo_children():
            w.destroy()

    def _show_auth(self):
        self._clear()
        AuthFrame(self, on_login=self._show_app).pack(fill="both", expand=True)

    def _show_app(self):
        self._clear()
        AppFrame(self, on_logout=self._show_auth).pack(fill="both", expand=True)


# ─────────────────────────────────────────────
# Entry
# ─────────────────────────────────────────────

if __name__ == "__main__":
    db.init_db()
    app = App()
    app.mainloop()
