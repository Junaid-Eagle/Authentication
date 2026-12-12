from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk


REQUIRED_FIELDS = ("user level", "user name", "password")
USER_LEVELS = ("Administrator", "Operator")


def load_credentials(config_path=None):
    path = Path(config_path) if config_path is not None else Path(__file__).with_name("Configuration.txt")
    users = []
    credentials = {}

    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = line.strip()
        if not line or line.startswith("#"):
            if not line and credentials:
                users.append(credentials)
                credentials = {}
            continue
        if "=" not in line:
            raise ValueError(f"Invalid configuration on line {line_number}; expected key = value.")

        key, value = (part.strip() for part in line.split("=", maxsplit=1))
        key = key.lower()
        if key in REQUIRED_FIELDS:
            if key in credentials:
                raise ValueError(f"Duplicate configuration value for '{key}'.")
            credentials[key] = value

    if credentials:
        users.append(credentials)

    if not users:
        raise ValueError("No user credentials found in the configuration.")

    for user in users:
        missing_fields = [field for field in REQUIRED_FIELDS if not user.get(field)]
        if missing_fields:
            raise ValueError(f"Missing configuration value(s): {', '.join(missing_fields)}.")
        if user["user level"] not in USER_LEVELS:
            raise ValueError(f"User level must be one of: {', '.join(USER_LEVELS)}.")

    return users


def main():
    root = tk.Tk()
    root.withdraw()

    try:
        users = load_credentials()
    except (OSError, ValueError) as error:
        messagebox.showerror("Configuration error", str(error), parent=root)
        root.destroy()
        return

    root.title("Authentication")
    root.resizable(False, False)
    root.deiconify()

    form = ttk.Frame(root, padding=20)
    form.grid()

    ttk.Label(form, text="User level:").grid(row=0, column=0, sticky="w", pady=5)
    level_var = tk.StringVar(value=users[0]["user level"])
    level_select = ttk.Combobox(
        form,
        textvariable=level_var,
        values=USER_LEVELS,
        state="readonly",
        width=27,
    )
    level_select.grid(row=0, column=1, pady=5)

    ttk.Label(form, text="User name:").grid(row=1, column=0, sticky="w", pady=5)
    username_entry = ttk.Entry(form, width=30)
    username_entry.grid(row=1, column=1, pady=5)

    ttk.Label(form, text="Password:").grid(row=2, column=0, sticky="w", pady=5)
    password_entry = ttk.Entry(form, width=30, show="*")
    password_entry.grid(row=2, column=1, pady=5)

    def authenticate():
        supplied = {
            "user level": level_var.get(),
            "user name": username_entry.get().strip(),
            "password": password_entry.get(),
        }
        if any(all(supplied[field] == user[field] for field in REQUIRED_FIELDS) for user in users):
            messagebox.showinfo(
                "Authentication successful",
                f"Welcome, {supplied['user name']}!",
                parent=root,
            )
            root.destroy()
        else:
            messagebox.showerror("Authentication failed", "The details entered are incorrect.", parent=root)
            password_entry.delete(0, tk.END)
            password_entry.focus_set()

    ttk.Button(form, text="Sign in", command=authenticate).grid(
        row=3, column=0, columnspan=2, pady=(15, 0)
    )
    def authenticate_on_enter(event):
        if event.keysym == "Return":
            authenticate()

    root.bind("<Return>", authenticate_on_enter)
    level_select.focus_set()
    root.mainloop()


if __name__ == "__main__":
    main()