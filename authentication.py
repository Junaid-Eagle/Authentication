from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk


REQUIRED_FIELDS = ("user level", "user name", "password")
USER_LEVELS = ("Administrator", "Operator")
WINDOW_DIMENSIONS = ("window width", "window height")
ENTRY_WIDTH = "entry width"
TEXT_SIZE = "text size"
ENTRY_TEXT_SIZE = "entry text size"
HEADER_MESSAGE = "header message"


def load_configuration(config_path=None):
    path = Path(config_path) if config_path is not None else Path(__file__).with_name("Configuration.txt")
    users = []
    credentials = {}
    dimensions = {}
    header_message = None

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
        if key == HEADER_MESSAGE:
            if header_message is not None:
                raise ValueError(f"Duplicate configuration value for '{key}'.")
            if not value:
                raise ValueError(f"'{key}' must not be empty.")
            header_message = value
        elif key in (*WINDOW_DIMENSIONS, ENTRY_WIDTH, TEXT_SIZE, ENTRY_TEXT_SIZE):
            if key in dimensions:
                raise ValueError(f"Duplicate configuration value for '{key}'.")
            try:
                dimension = int(value)
            except ValueError as error:
                raise ValueError(f"'{key}' must be a positive whole number.") from error
            if dimension <= 0:
                raise ValueError(f"'{key}' must be a positive whole number.")
            dimensions[key] = dimension
        elif key in REQUIRED_FIELDS:
            if key in credentials:
                raise ValueError(f"Duplicate configuration value for '{key}'.")
            credentials[key] = value

    if credentials:
        users.append(credentials)

    if any(key in dimensions for key in WINDOW_DIMENSIONS) and not all(
        key in dimensions for key in WINDOW_DIMENSIONS
    ):
        missing_dimensions = [key for key in WINDOW_DIMENSIONS if key not in dimensions]
        raise ValueError(f"Missing configuration value(s): {', '.join(missing_dimensions)}.")

    if not users:
        raise ValueError("No user credentials found in the configuration.")

    for user in users:
        missing_fields = [field for field in REQUIRED_FIELDS if not user.get(field)]
        if missing_fields:
            raise ValueError(f"Missing configuration value(s): {', '.join(missing_fields)}.")
        if user["user level"] not in USER_LEVELS:
            raise ValueError(f"User level must be one of: {', '.join(USER_LEVELS)}.")

    window_size = (
        (dimensions["window width"], dimensions["window height"])
        if all(key in dimensions for key in WINDOW_DIMENSIONS)
        else None
    )
    return (
        users,
        window_size,
        dimensions.get(ENTRY_WIDTH),
        dimensions.get(TEXT_SIZE),
        dimensions.get(ENTRY_TEXT_SIZE),
        header_message,
    )


def load_credentials(config_path=None):
    users, _, _, _, _, _ = load_configuration(config_path)
    return users


def user_names_for_level(users, user_level):
    return tuple(user["user name"] for user in users if user["user level"] == user_level)


def main():
    root = tk.Tk()
    root.withdraw()

    try:
        (
            users,
            window_size,
            entry_width,
            text_size,
            entry_text_size,
            header_message,
        ) = load_configuration()
    except (OSError, ValueError) as error:
        messagebox.showerror("Configuration error", str(error), parent=root)
        root.destroy()
        return

    root.title("Authentication")
    root.resizable(False, False)
    root.configure(background="navy")
    if window_size is not None:
        root.geometry(f"{window_size[0]}x{window_size[1]}")
    style = ttk.Style(root)
    style.configure("TFrame", background="navy")
    style.configure("TLabel", background="navy", foreground="white")
    style.configure(
        "Header.TLabel",
        background="navy",
        foreground="white",
        anchor="center",
        font=("TkDefaultFont", (text_size or 12) + 4, "bold"),
    )
    style.configure(
        "Clock.TLabel",
        background="navy",
        foreground="white",
        font=("TkDefaultFont", text_size or 10),
    )
    clock_label = ttk.Label(root, style="Clock.TLabel", anchor="e")
    clock_label.place(relx=1.0, x=-20, y=20, anchor="ne")

    def update_clock():
        clock_label.configure(text=datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        root.after(1000, update_clock)

    update_clock()
    if text_size is not None or entry_text_size is not None:
        if text_size is not None:
            font = ("TkDefaultFont", text_size)
            for widget_style in ("TLabel", "TButton", "TEntry", "TCombobox"):
                style.configure(widget_style, font=font)
        if entry_text_size is not None:
            entry_font = ("TkDefaultFont", entry_text_size)
            style.configure("TEntry", font=entry_font)
            style.configure("TCombobox", font=entry_font)

    root.columnconfigure(0, weight=1)
    root.rowconfigure(0, weight=1)
    form = ttk.Frame(root, padding=20)
    form.grid(row=0, column=0)
    form.columnconfigure(1, weight=1)
    field_width = entry_width if entry_width is not None else 30
    row_offset = 1 if header_message is not None else 0
    if header_message is not None:
        ttk.Label(
            form,
            text=header_message,
            style="Header.TLabel",
            anchor="center",
            justify="center",
        ).grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 15))

    available_levels = tuple(
        level for level in USER_LEVELS if user_names_for_level(users, level)
    )
    ttk.Label(form, text="User level:").grid(row=row_offset, column=0, sticky="w", pady=5)
    level_var = tk.StringVar(value=users[0]["user level"])
    level_select = ttk.Combobox(
        form,
        textvariable=level_var,
        values=available_levels,
        state="readonly",
        width=field_width,
    )
    level_select.grid(row=row_offset, column=1, sticky="ew", pady=5)

    ttk.Label(form, text="User name:").grid(row=row_offset + 1, column=0, sticky="w", pady=5)
    username_var = tk.StringVar()
    username_select = ttk.Combobox(
        form,
        textvariable=username_var,
        state="readonly",
        width=field_width,
    )
    username_select.grid(row=row_offset + 1, column=1, sticky="ew", pady=5)

    def update_user_names(event=None):
        names = user_names_for_level(users, level_var.get())
        username_select.configure(values=names)
        username_var.set(names[0] if names else "")

    level_select.bind("<<ComboboxSelected>>", update_user_names)
    update_user_names()

    ttk.Label(form, text="Password:").grid(row=row_offset + 2, column=0, sticky="w", pady=5)
    password_entry = ttk.Entry(form, width=field_width, show="*")
    password_entry.grid(row=row_offset + 2, column=1, sticky="ew", pady=5)

    def authenticate():
        supplied = {
            "user level": level_var.get(),
            "user name": username_var.get(),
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
        row=row_offset + 3, column=0, columnspan=2, pady=(15, 0)
    )
    def authenticate_on_enter(event):
        if event.keysym == "Return":
            authenticate()

    root.bind("<Return>", authenticate_on_enter)
    root.deiconify()
    root.update_idletasks()
    x = max((root.winfo_screenwidth() - root.winfo_width()) // 2, 0)
    y = max((root.winfo_screenheight() - root.winfo_height()) // 2, 0)
    root.geometry(f"+{x}+{y}")
    level_select.focus_set()
    root.mainloop()


if __name__ == "__main__":
    main()