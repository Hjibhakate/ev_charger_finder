import os
from bson.objectid import ObjectId
from datetime import datetime
from pymongo import MongoClient, GEOSPHERE
from pymongo.errors import DuplicateKeyError
from werkzeug.security import generate_password_hash, check_password_hash

import tkinter as tk
from tkinter import ttk, messagebox

# ==================== CONFIG ====================
DEFAULT_MONGO = "mongodb://localhost:27017/ev_charge_finder"

# Connect Mongo
client = MongoClient(os.getenv("MONGO_URI", DEFAULT_MONGO))
db = client.get_database()  # will use DB from URI path or default
# If URI had no DB path, ensure we use "ev_charge_finder"
if db.name in (None, "", "admin"):
    db = client["ev_charge_finder"]

# Ensure indexes
try:
    db.chargers.create_index([("location", GEOSPHERE)], background=True)
    db.users.create_index("username", unique=True)
except Exception as e:
    print("Index creation failed (ignored):", e)


# ==================== TKINTER GUI ====================
class EVApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("⚡ EV Charger Finder")
        self.geometry("900x600")
        self.minsize(860, 560)

        # Theme + styles
        self.style = ttk.Style(self)
        # Try to use a consistent theme; fallback is fine
        try:
            self.style.theme_use("clam")
        except Exception:
            pass
        self.configure(bg="#0f172a")
        self._build_styles()

        self.logged_in_user = None

        # UI
        self._build_header()
        self._build_content()

    # ---------- Styles ----------
    def _build_styles(self):
        self.style.configure("Header.TLabel", font=("Segoe UI", 16, "bold"),
                             foreground="white", background="#0f172a")
        self.style.configure("Sub.TLabel", font=("Segoe UI", 10),
                             foreground="#cbd5e1", background="#0f172a")
        self.style.configure("Card.TFrame", background="#111827", relief="flat")
        self.style.configure("Form.TLabel", background="#111827", foreground="#e5e7eb")
        self.style.configure("Treeview", background="#111827",
                             fieldbackground="#111827", foreground="#e5e7eb")
        self.style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))

    # ---------- Header ----------
    def _build_header(self):
        header = ttk.Frame(self, style="Card.TFrame", padding=16)
        header.pack(fill="x", padx=16, pady=(16, 8))

        ttk.Label(header, text="EV Charger Finder", style="Header.TLabel").pack(side="left")

        right = ttk.Frame(header, style="Card.TFrame")
        right.pack(side="right")

        self.user_label = ttk.Label(right, text="Not logged in", style="Sub.TLabel")
        self.user_label.pack(side="left", padx=(0, 8))

        ttk.Button(right, text="Login", command=self._open_login_popup).pack(side="left", padx=(0, 6))
        ttk.Button(right, text="Logout", command=self.logout_user).pack(side="left")

    # ---------- Tabs ----------
    def _build_content(self):
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=16, pady=8)

        self.auth_frame = self._auth_tab(self.notebook)
        self.add_frame = self._add_charger_tab(self.notebook)
        self.search_frame = self._search_tab(self.notebook)
        self.my_frame = self._my_chargers_tab(self.notebook)

        self.notebook.add(self.auth_frame, text=" Account ")
        self.notebook.add(self.add_frame, text=" Add Charger ")
        self.notebook.add(self.search_frame, text=" Find Chargers ")
        self.notebook.add(self.my_frame, text=" My Chargers ")

    # ---------- Account Tab ----------
    def _auth_tab(self, parent):
        frame = ttk.Frame(parent, style="Card.TFrame", padding=20)

        # Register
        reg = self._card(frame, "Create Account")
        self.reg_username = self._form_row(reg, "Username")
        self.reg_email = self._form_row(reg, "Email")
        self.reg_password = self._form_row(reg, "Password", show="*")
        ttk.Button(reg, text="Register", command=self.register_user).pack(pady=(8, 0), anchor="e")

        ttk.Label(frame, text="", style="Sub.TLabel").pack(pady=6)

        # Login (alternate to header popup)
        login = self._card(frame, "Login")
        self.login_username = self._form_row(login, "Username")
        self.login_password = self._form_row(login, "Password", show="*")
        ttk.Button(login, text="Login", command=self.login_user).pack(pady=(8, 0), anchor="e")

        return frame

    # ---------- Add Charger Tab ----------
    def _add_charger_tab(self, parent):
        frame = ttk.Frame(parent, style="Card.TFrame", padding=20)
        card = self._card(frame, "List a Charger")
        self.add_place = self._form_row(card, "Place (name/area)")
        self.add_type = self._form_row(card, "Type (Fast/Slow/CCS...)")
        self.add_capacity = self._form_row(card, "Capacity (kW)")
        ttk.Button(card, text="Add Charger", command=self.add_charger).pack(pady=(10, 0), anchor="e")
        return frame

    # ---------- Search Tab ----------
    def _search_tab(self, parent):
        frame = ttk.Frame(parent, style="Card.TFrame", padding=20)
        form = self._card(frame, "Find Chargers by Place")
        self.search_place = self._form_row(form, "Place")
        ttk.Button(form, text="Search", command=self.find_chargers).pack(pady=(10, 0), anchor="e")

        # Results
        table_card = self._card(frame, "Results")
        columns = ("place", "type", "capacity", "owner", "id")
        self.tree = ttk.Treeview(table_card, columns=columns, show="headings", height=12)
        for col, w in [("place", 220), ("type", 90), ("capacity", 100),
                       ("owner", 140), ("id", 240)]:
            self.tree.heading(col, text=col.capitalize())
            self.tree.column(col, width=w, anchor="w")
        self.tree.pack(fill="both", expand=True, pady=(8, 0))
        return frame

    # ---------- My Chargers Tab ----------
    def _my_chargers_tab(self, parent):
        frame = ttk.Frame(parent, style="Card.TFrame", padding=20)
        table_card = self._card(frame, "My Chargers")

        columns = ("place", "type", "capacity", "id")
        self.my_tree = ttk.Treeview(table_card, columns=columns, show="headings", height=12)
        for col, w in [("place", 220), ("type", 100), ("capacity", 100), ("id", 240)]:
            self.my_tree.heading(col, text=col.capitalize())
            self.my_tree.column(col, width=w, anchor="w")
        self.my_tree.pack(fill="both", expand=True, pady=(8, 0))

        btn_frame = ttk.Frame(frame, style="Card.TFrame")
        btn_frame.pack(fill="x", pady=(8, 0), padx=8)
        ttk.Button(btn_frame, text="Refresh", command=self.load_my_chargers).pack(side="right", padx=(6, 0))
        ttk.Button(btn_frame, text="Delete Selected", command=self.delete_charger).pack(side="right")
        return frame

    # ---------- Helpers ----------
    def _card(self, parent, title):
        wrapper = ttk.Frame(parent, style="Card.TFrame")
        wrapper.pack(fill="x", pady=8)
        ttk.Label(wrapper, text=title, style="Form.TLabel",
                  font=("Segoe UI", 12, "bold")).pack(anchor="w", padx=12, pady=(12, 0))
        inner = ttk.Frame(wrapper, style="Card.TFrame", padding=12)
        inner.pack(fill="x", padx=6, pady=(4, 10))
        return inner

    def _form_row(self, parent, label, show=None, default=""):
        row = ttk.Frame(parent, style="Card.TFrame")
        row.pack(fill="x", pady=6)
        ttk.Label(row, text=label, style="Form.TLabel", width=22).pack(side="left")
        var = tk.StringVar(value=default)
        entry = ttk.Entry(row, textvariable=var, show=show)
        entry.pack(side="left", fill="x", expand=True)
        return var

    # ---------- Header Login Popup ----------
    def _open_login_popup(self):
        popup = tk.Toplevel(self)
        popup.title("Login")
        popup.geometry("340x200")
        popup.transient(self)
        popup.grab_set()

        frm = ttk.Frame(popup, padding=12)
        frm.pack(fill="both", expand=True)

        ttk.Label(frm, text="Username:").pack(anchor="w", pady=(6, 2))
        username_var = tk.StringVar()
        ttk.Entry(frm, textvariable=username_var).pack(fill="x")

        ttk.Label(frm, text="Password:").pack(anchor="w", pady=(10, 2))
        password_var = tk.StringVar()
        ttk.Entry(frm, textvariable=password_var, show="*").pack(fill="x")

        def attempt_login():
            username = username_var.get().strip()
            password = password_var.get().strip()
            if not username or not password:
                messagebox.showwarning("Validation", "Enter username and password", parent=popup)
                return
            user = db.users.find_one({"username": username})
            if user and check_password_hash(user["password"], password):
                self.logged_in_user = user
                self.user_label.config(text=f"Logged in as {username}")
                messagebox.showinfo("Login", "Login successful ✅", parent=popup)
                popup.destroy()
                self.load_my_chargers()
            else:
                messagebox.showerror("Login", "Invalid credentials", parent=popup)

        ttk.Button(frm, text="Login", command=attempt_login).pack(pady=12)

    # ---------- Auth ----------
    def register_user(self):
        username = self.reg_username.get().strip()
        email = self.reg_email.get().strip()
        password = self.reg_password.get().strip()
        if not username or not email or not password:
            messagebox.showwarning("Validation", "Fill all fields.")
            return
        try:
            user_doc = {"username": username, "email": email,
                        "password": generate_password_hash(password), "created_at": datetime.utcnow()}
            db.users.insert_one(user_doc)
            messagebox.showinfo("Register", "Registration successful ✅")
            # clear fields
            self.reg_username.set("")
            self.reg_email.set("")
            self.reg_password.set("")
        except DuplicateKeyError:
            messagebox.showerror("Register", "Username already exists.")
        except Exception as e:
            messagebox.showerror("Register", f"Failed to register: {e}")

    def login_user(self):
        username = self.login_username.get().strip()
        password = self.login_password.get().strip()
        if not username or not password:
            messagebox.showwarning("Validation", "Enter username and password.")
            return
        user = db.users.find_one({"username": username})
        if user and check_password_hash(user["password"], password):
            self.logged_in_user = user
            self.user_label.config(text=f"Logged in as {username}")
            messagebox.showinfo("Login", "Login successful ✅")
            # clear login fields
            self.login_username.set("")
            self.login_password.set("")
            self.load_my_chargers()
        else:
            messagebox.showerror("Login", "Invalid credentials")

    def logout_user(self):
        if not self.logged_in_user:
            messagebox.showinfo("Logout", "You are not logged in.")
            return
        self.logged_in_user = None
        self.user_label.config(text="Not logged in")
        # clear my chargers table
        for i in self.my_tree.get_children():
            self.my_tree.delete(i)
        messagebox.showinfo("Logout", "Logged out ✅")

    # ---------- Chargers ----------
    def add_charger(self):
        if not self.logged_in_user:
            messagebox.showwarning("Auth", "Login first.")
            return
        place = self.add_place.get().strip()
        typ = self.add_type.get().strip()
        try:
            cap = int(self.add_capacity.get().strip())
        except Exception:
            messagebox.showwarning("Validation", "Capacity must be a number.")
            return
        if not place or not typ:
            messagebox.showwarning("Validation", "Place and Type are required.")
            return

        charger = {
            "owner": self.logged_in_user["_id"],
            "place": place,
            "type": typ,
            "capacity": cap,
            "available": True,
            "details": "",
            "created_at": datetime.utcnow()
        }
        try:
            res = db.chargers.insert_one(charger)
            messagebox.showinfo("Charger", f"Charger added ✅\nID: {res.inserted_id}")
            # clear add form
            self.add_place.set("")
            self.add_type.set("")
            self.add_capacity.set("")
            # refresh my chargers list if viewing
            self.load_my_chargers()
        except Exception as e:
            messagebox.showerror("Charger", f"Failed to add charger: {e}")

    def find_chargers(self):
        place = self.search_place.get().strip()
        if not place:
            messagebox.showwarning("Validation", "Enter a place.")
            return
        try:
            chargers = list(db.chargers.find({"place": {"$regex": place, "$options": "i"}}).limit(200))
        except Exception as e:
            messagebox.showerror("Search", f"Search failed: {e}")
            return

        for i in self.tree.get_children():
            self.tree.delete(i)
        for c in chargers:
            owner_display = str(c.get("owner", ""))[:12]
            self.tree.insert("", "end", values=(
                c.get("place", ""),
                c.get("type", ""),
                f"{c.get('capacity', '')} kW",
                owner_display,
                str(c.get("_id"))
            ))

    def load_my_chargers(self):
        if not self.logged_in_user:
            # do nothing
            return
        try:
            chargers = list(db.chargers.find({"owner": self.logged_in_user["_id"]}))
        except Exception as e:
            messagebox.showerror("My Chargers", f"Failed to load: {e}")
            return

        for i in self.my_tree.get_children():
            self.my_tree.delete(i)
        for c in chargers:
            self.my_tree.insert("", "end", values=(
                c.get("place", ""),
                c.get("type", ""),
                f"{c.get('capacity', '')} kW",
                str(c.get("_id"))
            ))

    def delete_charger(self):
        selected = self.my_tree.selection()
        if not selected:
            messagebox.showwarning("Delete", "Select a charger to delete.")
            return
        charger_id = self.my_tree.item(selected[0], "values")[3]
        if not messagebox.askyesno("Confirm", "Delete the selected charger?"):
            return
        try:
            res = db.chargers.delete_one({"_id": ObjectId(charger_id), "owner": self.logged_in_user["_id"]})
            if res.deleted_count:
                messagebox.showinfo("Delete", "Charger deleted ✅")
            else:
                messagebox.showwarning("Delete", "Could not delete (not found or not owner).")
            self.load_my_chargers()
        except Exception as e:
            messagebox.showerror("Delete", f"Delete failed: {e}")


if __name__ == "__main__":
    app = EVApp()
    app.mainloop()
