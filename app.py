#!/usr/bin/env python3
"""
Fake Windows Update - Minimal Control Center
Simple & minimal interface for selecting OS version, screen type,
custom shortcut key, toggling Windows startup, and controlling the background listener.
"""

import os
import sys
import re
import json
import time
import pathlib
import subprocess
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

# Paths
APP_DIR = pathlib.Path(__file__).parent.resolve()
CONFIG_FILE = APP_DIR / "config.json"
PID_FILE = APP_DIR / "ahk_listener.pid"
SCREENS_DIR = APP_DIR / "screens"
INDEX_HTML = SCREENS_DIR / "index.html"
AHK_SCRIPT = APP_DIR / "hotkey_listener.ahk"

# Windows Startup Directory
STARTUP_DIR = pathlib.Path(os.path.expandvars(r"%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"))
STARTUP_SHORTCUT = STARTUP_DIR / "FakeWindowsUpdateListener.lnk"

# Mappings
OS_MAP = {
    "Windows 11": "win11",
    "Windows 10": "win10",
    "Windows 7": "win7",
    "Windows XP": "winxp",
    "macOS (Apple)": "macos",
    "Ubuntu 22.04 LTS": "ubuntu",
    "ChromeOS": "chromeos",
    "Android System": "android"
}
REVERSE_OS_MAP = {v: k for k, v in OS_MAP.items()}

TYPE_MAP = {
    "Windows Update": "update",
    "Blue Screen Error (BSOD)": "bsod"
}
REVERSE_TYPE_MAP = {v: k for k, v in TYPE_MAP.items()}

HOTKEY_PRESETS = [
    ("Ctrl + Alt + U", "^!u"),
    ("Ctrl + Shift + U", "^+u"),
    ("Ctrl + Alt + W", "^!w"),
    ("Win + Ctrl + U", "#^u"),
    ("F9", "F9"),
    ("F12", "F12"),
    ("Custom Key...", "custom")
]

DEFAULT_CONFIG = {
    "selected_os": "win11",
    "screen_type": "update",
    "hotkey": "^!u",
    "hotkey_display": "Ctrl + Alt + U",
    "speed": "realistic",
    "start_pct": 0,
    "run_on_startup": False
}


def parse_shortcut(text):
    """Convert human-readable shortcut or raw AHK string to (display_name, ahk_code)."""
    text = text.strip()
    if not text:
        return None, None

    # Handle raw AHK symbols
    if any(text.startswith(m) for m in ['^', '!', '+', '#']):
        mods = []
        key = text
        for symbol, name in [('^', 'Ctrl'), ('!', 'Alt'), ('+', 'Shift'), ('#', 'Win')]:
            if symbol in key:
                mods.append(name)
                key = key.replace(symbol, '')
        key = key.strip()
        disp = ' + '.join(mods + [key.upper()]) if mods else key
        ahk = ''
        if 'Ctrl' in mods: ahk += '^'
        if 'Alt' in mods: ahk += '!'
        if 'Shift' in mods: ahk += '+'
        if 'Win' in mods: ahk += '#'
        ahk += key.lower() if len(key) == 1 else key
        return disp, ahk

    # Split by plus/minus/spaces
    parts = [p.strip() for p in re.split(r'[\+\-\s]+', text) if p.strip()]
    mods = []
    key = ''
    for p in parts:
        plow = p.lower()
        if plow in ['ctrl', 'control']:
            mods.append('Ctrl')
        elif plow in ['alt']:
            mods.append('Alt')
        elif plow in ['shift']:
            mods.append('Shift')
        elif plow in ['win', 'windows']:
            mods.append('Win')
        else:
            key = p
    if not key:
        return None, None

    disp_parts = []
    ahk = ''
    if 'Ctrl' in mods: disp_parts.append('Ctrl'); ahk += '^'
    if 'Alt' in mods: disp_parts.append('Alt'); ahk += '!'
    if 'Shift' in mods: disp_parts.append('Shift'); ahk += '+'
    if 'Win' in mods: disp_parts.append('Win'); ahk += '#'
    disp_parts.append(key.upper())
    ahk += (key.lower() if len(key) == 1 else key)
    return ' + '.join(disp_parts), ahk


def load_config():
    if CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                cfg = DEFAULT_CONFIG.copy()
                cfg.update(data)
                return cfg
        except Exception:
            pass
    return DEFAULT_CONFIG.copy()


def save_config(cfg):
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)
        return True
    except Exception as e:
        print(f"Error saving config: {e}")
        return False


def find_ahk_executable():
    candidates = [
        APP_DIR / "bin" / "AutoHotkey64.exe",
        APP_DIR / "bin" / "AutoHotkey.exe",
        pathlib.Path(r"C:\Program Files\AutoHotkey\v2\AutoHotkey64.exe"),
        pathlib.Path(r"C:\Program Files\AutoHotkey\v2\AutoHotkey.exe"),
        pathlib.Path(r"C:\Program Files\AutoHotkey\AutoHotkey64.exe"),
    ]
    for c in candidates:
        if c.exists():
            return str(c)
    return None


def find_browser_executable():
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Edge\Application\msedge.exe"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    return None


def is_process_running(pid):
    if pid <= 0:
        return False
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        STILL_ACTIVE = 259
        handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not handle:
            return False
        exit_code = ctypes.c_ulong()
        kernel32.GetExitCodeProcess(handle, ctypes.byref(exit_code))
        kernel32.CloseHandle(handle)
        return exit_code.value == STILL_ACTIVE
    except Exception:
        return False


def get_listener_status():
    if PID_FILE.exists():
        try:
            val = PID_FILE.read_text(encoding="utf-8").strip()
            if val.isdigit():
                pid = int(val)
                if is_process_running(pid):
                    return True, pid
        except Exception:
            pass
        try:
            PID_FILE.unlink(missing_ok=True)
        except Exception:
            pass
    return False, None


def start_listener():
    is_running, pid = get_listener_status()
    if is_running:
        return True, f"Running (PID: {pid})"

    ahk_exe = find_ahk_executable()
    if not ahk_exe:
        return False, "AutoHotkey executable not found."

    try:
        DETACHED_PROCESS = 0x00000008
        CREATE_NO_WINDOW = 0x08000000
        flags = DETACHED_PROCESS | CREATE_NO_WINDOW

        proc = subprocess.Popen(
            [ahk_exe, str(AHK_SCRIPT)],
            cwd=str(APP_DIR),
            creationflags=flags,
            close_fds=True
        )

        time.sleep(0.3)
        is_running, new_pid = get_listener_status()
        if not new_pid:
            new_pid = proc.pid
            try:
                PID_FILE.write_text(str(new_pid), encoding="utf-8")
            except Exception:
                pass

        return True, f"Started (PID: {new_pid})"
    except Exception as e:
        return False, str(e)


def stop_listener():
    is_running, pid = get_listener_status()
    if is_running and pid:
        try:
            subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True)
        except Exception:
            pass

    try:
        if PID_FILE.exists():
            PID_FILE.unlink(missing_ok=True)
    except Exception:
        pass

    try:
        subprocess.run(
            ["wmic", "process", "where", f"CommandLine like '%{AHK_SCRIPT.name}%'", "call", "terminate"],
            capture_output=True
        )
    except Exception:
        pass

    return True, "Stopped"


def set_startup_shortcut(enable: bool):
    """Adds or removes the AutoHotkey listener shortcut in Windows Startup folder."""
    try:
        if enable:
            ahk_exe = find_ahk_executable()
            if not ahk_exe:
                return False, "AutoHotkey executable not found."

            STARTUP_DIR.mkdir(parents=True, exist_ok=True)
            # Create shortcut cleanly using PowerShell ScriptBlock with [char]34 (ASCII quote)
            ps_cmd = (
                f"$ws = New-Object -ComObject WScript.Shell; "
                f"$s = $ws.CreateShortcut('{str(STARTUP_SHORTCUT)}'); "
                f"$s.TargetPath = '{str(ahk_exe)}'; "
                f"$s.Arguments = [char]34 + '{str(AHK_SCRIPT)}' + [char]34; "
                f"$s.WorkingDirectory = '{str(APP_DIR)}'; "
                f"$s.Description = 'Fake Windows Update Background Listener'; "
                f"$s.Save()"
            )
            subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd], capture_output=True)
            return True, "Added to Windows Startup"
        else:
            if STARTUP_SHORTCUT.exists():
                STARTUP_SHORTCUT.unlink(missing_ok=True)
            return True, "Removed from Windows Startup"
    except Exception as e:
        return False, f"Failed updating Startup: {e}"


def launch_screen(os_key=None, type_key=None):
    cfg = load_config()
    sel_os = os_key or cfg.get("selected_os", "win11")
    sel_type = type_key or cfg.get("screen_type", "update")
    speed = cfg.get("speed", "realistic")

    browser = find_browser_executable()
    file_url = f"file:///{str(INDEX_HTML).replace(os.sep, '/')}?os={sel_os}&type={sel_type}&speed={speed}"

    try:
        if browser:
            cmd = [
                browser,
                f"--app={file_url}",
                "--kiosk",
                "--edge-kiosk-type=fullscreen",
                "--no-first-run",
                "--disable-pinch"
            ]
            subprocess.Popen(cmd)
        else:
            import webbrowser
            webbrowser.open(file_url)
        return True, "Screen launched!"
    except Exception as e:
        return False, str(e)


# ==============================================================================
# Minimal GUI
# ==============================================================================

class MinimalApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Fake Windows Update")
        self.geometry("440x510")
        self.resizable(False, False)

        # Styling Palette
        self.bg = "#18181b"          # Dark Zinc
        self.card_bg = "#27272a"
        self.fg = "#f4f4f5"
        self.fg_muted = "#a1a1aa"
        self.accent = "#0078d4"      # Windows Blue
        self.accent_hover = "#1084d8"
        self.green = "#22c55e"
        self.red = "#ef4444"

        self.configure(bg=self.bg)

        # Config state
        self.config_data = load_config()

        # Check if startup shortcut actually exists
        startup_active = STARTUP_SHORTCUT.exists() or self.config_data.get("run_on_startup", False)

        current_os_key = self.config_data.get("selected_os", "win11")
        current_type_key = self.config_data.get("screen_type", "update")
        self.current_hotkey_disp = self.config_data.get("hotkey_display", "Ctrl + Alt + U")
        self.current_hotkey_ahk = self.config_data.get("hotkey", "^!u")

        self.os_var = tk.StringVar(value=REVERSE_OS_MAP.get(current_os_key, "Windows 11"))
        self.type_var = tk.StringVar(value=REVERSE_TYPE_MAP.get(current_type_key, "Windows Update"))
        self.hotkey_disp_var = tk.StringVar(value=self.current_hotkey_disp)
        self.startup_var = tk.BooleanVar(value=startup_active)
        self.status_var = tk.StringVar(value="Checking...")

        self.build_ui()
        self.poll_status()

    def build_ui(self):
        # Outer Padding Container
        container = tk.Frame(self, bg=self.bg, padx=26, pady=20)
        container.pack(fill="both", expand=True)

        # Minimal Header
        lbl_title = tk.Label(
            container,
            text="🪟 Fake Windows Update",
            font=("Segoe UI", 16, "bold"),
            fg=self.fg,
            bg=self.bg
        )
        lbl_title.pack(anchor="w")

        lbl_sub = tk.Label(
            container,
            text="Select screen, choose shortcut, and trigger globally.",
            font=("Segoe UI", 9),
            fg=self.fg_muted,
            bg=self.bg
        )
        lbl_sub.pack(anchor="w", pady=(2, 14))

        # Main Options Card
        card = tk.Frame(container, bg=self.card_bg, padx=18, pady=14, bd=1, relief="solid")
        card.pack(fill="x", pady=(0, 14))

        # 1. OS Version Dropdown
        tk.Label(
            card,
            text="OS Version:",
            font=("Segoe UI", 10, "bold"),
            fg=self.fg,
            bg=self.card_bg
        ).pack(anchor="w", pady=(0, 3))

        self.combo_os = ttk.Combobox(
            card,
            textvariable=self.os_var,
            values=list(OS_MAP.keys()),
            state="readonly",
            font=("Segoe UI", 10)
        )
        self.combo_os.pack(fill="x", pady=(0, 10))
        self.combo_os.bind("<<ComboboxSelected>>", self.on_config_change)

        # 2. Screen Type Dropdown
        tk.Label(
            card,
            text="Screen Type:",
            font=("Segoe UI", 10, "bold"),
            fg=self.fg,
            bg=self.card_bg
        ).pack(anchor="w", pady=(0, 3))

        self.combo_type = ttk.Combobox(
            card,
            textvariable=self.type_var,
            values=list(TYPE_MAP.keys()),
            state="readonly",
            font=("Segoe UI", 10)
        )
        self.combo_type.pack(fill="x", pady=(0, 10))
        self.combo_type.bind("<<ComboboxSelected>>", self.on_config_change)

        # 3. Shortcut Key Dropdown (with Custom Key option at the end)
        tk.Label(
            card,
            text="Shortcut Key:",
            font=("Segoe UI", 10, "bold"),
            fg=self.fg,
            bg=self.card_bg
        ).pack(anchor="w", pady=(0, 3))

        # Build dropdown values
        combo_keys = [p[0] for p in HOTKEY_PRESETS]
        if self.current_hotkey_disp not in [p[0] for p in HOTKEY_PRESETS[:-1]]:
            # It's an existing custom key, insert it before "Custom Key..."
            combo_keys.insert(-1, f"Custom: {self.current_hotkey_disp}")
            self.hotkey_disp_var.set(f"Custom: {self.current_hotkey_disp}")

        self.combo_hotkey = ttk.Combobox(
            card,
            textvariable=self.hotkey_disp_var,
            values=combo_keys,
            state="readonly",
            font=("Segoe UI", 10)
        )
        self.combo_hotkey.pack(fill="x", pady=(0, 10))
        self.combo_hotkey.bind("<<ComboboxSelected>>", self.on_hotkey_dropdown_selected)

        # 4. Checkbox: "Run on Windows start"
        self.chk_startup = tk.Checkbutton(
            card,
            text="Run on Windows start",
            variable=self.startup_var,
            font=("Segoe UI", 10),
            fg=self.fg,
            bg=self.card_bg,
            activebackground=self.card_bg,
            activeforeground=self.fg,
            selectcolor=self.bg,
            command=self.on_startup_toggle
        )
        self.chk_startup.pack(anchor="w", pady=(2, 2))

        # Status & Hotkey Info
        status_box = tk.Frame(container, bg=self.bg)
        status_box.pack(fill="x", pady=(0, 12))

        self.lbl_status = tk.Label(
            status_box,
            textvariable=self.status_var,
            font=("Segoe UI", 9, "bold"),
            fg=self.green,
            bg=self.bg
        )
        self.lbl_status.pack(anchor="w")

        # Action Buttons
        btn_box = tk.Frame(container, bg=self.bg)
        btn_box.pack(fill="x", pady=(0, 10))

        self.btn_toggle_listener = tk.Button(
            btn_box,
            text="Start Background Listener",
            font=("Segoe UI", 9, "bold"),
            bg="#16a34a",
            fg="#ffffff",
            activebackground="#15803d",
            activeforeground="#ffffff",
            relief="flat",
            padx=12,
            pady=7,
            cursor="hand2",
            command=self.on_toggle_listener
        )
        self.btn_toggle_listener.pack(side="left", fill="x", expand=True, padx=(0, 8))

        self.btn_test = tk.Button(
            btn_box,
            text="Preview Screen Now",
            font=("Segoe UI", 9, "bold"),
            bg=self.accent,
            fg="#ffffff",
            activebackground=self.accent_hover,
            activeforeground="#ffffff",
            relief="flat",
            padx=12,
            pady=7,
            cursor="hand2",
            command=self.on_test_screen
        )
        self.btn_test.pack(side="right", fill="x", expand=True)

        # Subtle bottom shortcuts note
        self.lbl_hint = tk.Label(
            container,
            text=f"Toggle Key: {self.current_hotkey_disp} (Press to Show / Hide)  •  Esc to Exit Screen\nAll other keys & mouse cursor are locked while screen is active.",
            font=("Segoe UI", 8),
            fg=self.fg_muted,
            bg=self.bg,
            justify="center"
        )
        self.lbl_hint.pack(side="bottom", pady=(2, 0))

    def on_hotkey_dropdown_selected(self, event=None):
        selected = self.combo_hotkey.get()

        if selected == "Custom Key...":
            # Prompt user for custom shortcut
            custom_input = simpledialog.askstring(
                "Custom Shortcut Key",
                "Enter your custom shortcut key combination:\n(e.g., 'Ctrl+Alt+K', 'Ctrl+Shift+F10', or 'F8')",
                parent=self
            )
            if custom_input:
                disp, ahk = parse_shortcut(custom_input)
                if disp and ahk:
                    self.current_hotkey_disp = disp
                    self.current_hotkey_ahk = ahk

                    # Update dropdown values
                    new_val = f"Custom: {disp}"
                    cur_values = list(self.combo_hotkey["values"])
                    if "Custom Key..." in cur_values:
                        idx = cur_values.index("Custom Key...")
                        cur_values.insert(idx, new_val)
                    else:
                        cur_values.append(new_val)
                    self.combo_hotkey["values"] = cur_values
                    self.combo_hotkey.set(new_val)
                    self.hotkey_disp_var.set(new_val)

                    self.apply_hotkey_change()
                    messagebox.showinfo("Custom Key Set", f"Shortcut successfully set to:\n{disp}")
                else:
                    messagebox.showerror("Invalid Shortcut", "Could not understand that key combination.\nPlease try formats like 'Ctrl+Alt+K' or 'F8'.")
                    self.combo_hotkey.set(self.current_hotkey_disp)
            else:
                self.combo_hotkey.set(self.current_hotkey_disp)
        else:
            # Check presets
            for name, code in HOTKEY_PRESETS:
                if name == selected:
                    self.current_hotkey_disp = name
                    self.current_hotkey_ahk = code
                    self.apply_hotkey_change()
                    break

    def apply_hotkey_change(self):
        cfg = load_config()
        cfg["hotkey"] = self.current_hotkey_ahk
        cfg["hotkey_display"] = self.current_hotkey_disp
        save_config(cfg)

        self.lbl_hint.config(
            text=f"Toggle Key: {self.current_hotkey_disp} (Press to Show / Hide)  •  Esc to Exit Screen\nAll other keys & mouse cursor are locked while screen is active."
        )

        # If listener is currently running, restart it to reload new hotkey
        is_running, _ = get_listener_status()
        if is_running:
            stop_listener()
            time.sleep(0.3)
            start_listener()

        self.poll_status()

    def on_config_change(self, event=None):
        os_key = OS_MAP.get(self.os_var.get(), "win11")
        type_key = TYPE_MAP.get(self.type_var.get(), "update")
        cfg = load_config()
        cfg["selected_os"] = os_key
        cfg["screen_type"] = type_key
        save_config(cfg)

    def on_startup_toggle(self):
        enabled = self.startup_var.get()
        cfg = load_config()
        cfg["run_on_startup"] = enabled
        save_config(cfg)

        ok, msg = set_startup_shortcut(enabled)
        if enabled and ok:
            start_listener()
            messagebox.showinfo("Windows Startup", "AutoHotkey script added to Windows Startup folder.\nIt will automatically launch in the background when the system boots!")
        elif not enabled and ok:
            messagebox.showinfo("Windows Startup", "Removed from Windows Startup folder.")
        self.poll_status()

    def on_toggle_listener(self):
        self.on_config_change()
        is_running, _ = get_listener_status()
        if is_running:
            stop_listener()
        else:
            start_listener()
        self.poll_status()

    def on_test_screen(self):
        self.on_config_change()
        os_key = OS_MAP.get(self.os_var.get(), "win11")
        type_key = TYPE_MAP.get(self.type_var.get(), "update")
        launch_screen(os_key, type_key)

    def poll_status(self):
        is_running, pid = get_listener_status()
        if is_running:
            self.status_var.set(f"● Listener Active (PID: {pid}) • Press {self.current_hotkey_disp} to toggle")
            self.lbl_status.config(fg=self.green)
            self.btn_toggle_listener.config(
                text="Stop Background Listener",
                bg="#dc2626",
                activebackground="#b91c1c"
            )
        else:
            self.status_var.set("○ Listener Stopped (Not listening for hotkey)")
            self.lbl_status.config(fg=self.fg_muted)
            self.btn_toggle_listener.config(
                text="Start Background Listener",
                bg="#16a34a",
                activebackground="#15803d"
            )

        self.after(1200, self.poll_status)


# ==============================================================================
# CLI Entrypoint
# ==============================================================================

def main():
    if len(sys.argv) > 1:
        arg = sys.argv[1].lower()
        if arg in ["--start", "-s"]:
            ok, msg = start_listener()
            print(msg)
            sys.exit(0 if ok else 1)
        elif arg in ["--stop", "-k"]:
            ok, msg = stop_listener()
            print(msg)
            sys.exit(0 if ok else 1)
        elif arg in ["--status"]:
            is_running, pid = get_listener_status()
            print(f"Running (PID: {pid})" if is_running else "Stopped")
            sys.exit(0)
        elif arg in ["--launch", "-l"]:
            os_arg = sys.argv[2] if len(sys.argv) > 2 else "win11"
            type_arg = sys.argv[3] if len(sys.argv) > 3 else "update"
            ok, msg = launch_screen(os_arg, type_arg)
            print(msg)
            sys.exit(0 if ok else 1)

    app = MinimalApp()
    app.mainloop()


if __name__ == "__main__":
    main()
