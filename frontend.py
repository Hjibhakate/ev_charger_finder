import tkinter as tk
from tkinter import messagebox, simpledialog
import requests

BASE_URL = "http://127.0.0.1:5000"  # your Flask API
auth_token = None  # will hold JWT after login


def register_user():
    username = simpledialog.askstring("Register", "Enter username:")
    email = simpledialog.askstring("Register", "Enter email:")
    password = simpledialog.askstring("Register", "Enter password:", show="*")
    if not username or not email or not password:
        return

    response = requests.post(f"{BASE_URL}/register", json={
        "username": username,
        "email": email,
        "password": password
    })
    messagebox.showinfo("Register", response.json().get("message"))


def login_user():
    global auth_token
    username = simpledialog.askstring("Login", "Enter username:")
    password = simpledialog.askstring("Login", "Enter password:", show="*")
    if not username or not password:
        return

    response = requests.post(f"{BASE_URL}/login", json={
        "username": username,
        "password": password
    })

    if response.status_code == 200:
        auth_token = response.json()["access_token"]
        messagebox.showinfo("Login", "Login successful ✅")
    else:
        messagebox.showerror("Login", "Invalid credentials")


def add_charger():
    global auth_token
    if not auth_token:
        messagebox.showwarning("Error", "Please login first")
        return

    lat = float(simpledialog.askstring("Charger", "Enter latitude:"))
    lon = float(simpledialog.askstring("Charger", "Enter longitude:"))
    type_ = simpledialog.askstring("Charger", "Enter type (Fast/Slow):")
    cap = int(simpledialog.askstring("Charger", "Enter capacity (kW):"))

    response = requests.post(f"{BASE_URL}/chargers",
                             json={
                                 "latitude": lat,
                                 "longitude": lon,
                                 "type": type_,
                                 "capacity": cap
                             },
                             headers={"Authorization": f"Bearer {auth_token}"})
    messagebox.showinfo("Add Charger", response.json().get("message"))


def list_chargers():
    lat = float(simpledialog.askstring("Search", "Enter latitude:"))
    lon = float(simpledialog.askstring("Search", "Enter longitude:"))
    dist = int(simpledialog.askstring("Search", "Enter max distance (meters):"))

    response = requests.get(f"{BASE_URL}/chargers",
                            params={"latitude": lat, "longitude": lon, "max_distance": dist})

    if response.status_code == 200:
        chargers = response.json()
        if not chargers:
            messagebox.showinfo("Chargers", "No chargers found nearby.")
        else:
            text = "\n".join([f"Type: {c['type']}, Capacity: {c['capacity']} kW, Location: {c['location']['coordinates']}" for c in chargers])
            messagebox.showinfo("Chargers", text)
    else:
        messagebox.showerror("Error", response.text)


# Tkinter GUI
root = tk.Tk()
root.title("⚡ EV Charger Finder (Python GUI)")

tk.Button(root, text="Register", width=20, command=register_user).pack(pady=5)
tk.Button(root, text="Login", width=20, command=login_user).pack(pady=5)
tk.Button(root, text="Add Charger", width=20, command=add_charger).pack(pady=5)
tk.Button(root, text="Find Chargers", width=20, command=list_chargers).pack(pady=5)

root.mainloop()

