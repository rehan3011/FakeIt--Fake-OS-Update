#!/usr/bin/env python3
"""
FakeIt - Professional Control Center
Select OS version, screen mode, customize global shortcut,
and enable automated boot launch with instant cursor hiding and complete lockdown.
"""

import os
import sys
import re
import json
import time
import shutil
import pathlib
import threading
import subprocess
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

# Paths (persistent runtime dir for PyInstaller --onefile so assets aren't deleted on exit)
def _safe_copy_file(src: pathlib.Path, dst: pathlib.Path):
    """Copy a file, skipping gracefully if destination is locked by a running process."""
    try:
        dst.parent.mkdir(parents=True, exist_ok=True)
        if dst.exists() and src.suffix.lower() == ".exe" and dst.stat().st_size == src.stat().st_size:
            return
        shutil.copy2(src, dst)
    except (PermissionError, OSError):
        # Likely AutoHotkey64.exe already running from the persistent folder; keep using it
        if not dst.exists():
            raise


def _init_paths():
    if getattr(sys, "frozen", False):
        exe_dir = pathlib.Path(sys.executable).parent.resolve()
        meipass = pathlib.Path(getattr(sys, "_MEIPASS", exe_dir)).resolve()
        # Check if running as a --onefile build (meipass is a temp dir outside exe_dir)
        is_onefile = exe_dir not in meipass.parents and meipass != exe_dir
        if is_onefile:
            base_dir = pathlib.Path(os.environ.get("LOCALAPPDATA", str(exe_dir))) / "FakeIt"
            base_dir.mkdir(parents=True, exist_ok=True)
            # Sync bundled read-only assets into persistent folder so detached AHK & browser keep working after exe exits
            for name in ("bin", "screens", "assets", "hotkey_listener.ahk"):
                src = meipass / name
                dst = base_dir / name
                if src.exists():
                    if src.is_dir():
                        for item in src.rglob("*"):
                            if item.is_file():
                                rel = item.relative_to(src)
                                _safe_copy_file(item, dst / rel)
                    else:
                        _safe_copy_file(src, dst)
            # Seed config.json only if user doesn't have one yet
            cfg_dst = base_dir / "config.json"
            cfg_src = meipass / "config.json"
            if not cfg_dst.exists() and cfg_src.exists():
                _safe_copy_file(cfg_src, cfg_dst)
            return base_dir
        # --onedir build: assets live persistently inside _internal alongside the exe
        if (exe_dir / "screens").exists() and (exe_dir / "hotkey_listener.ahk").exists():
            return exe_dir
        return meipass
    return pathlib.Path(__file__).parent.resolve()


APP_DIR = _init_paths()
CONFIG_FILE = APP_DIR / "config.json"
PID_FILE = APP_DIR / "ahk_listener.pid"
SCREENS_DIR = APP_DIR / "screens"
INDEX_HTML = SCREENS_DIR / "index.html"
ASSETS_DIR = APP_DIR / "assets"
ICON_ICO = ASSETS_DIR / "icon.ico"
ICON_PNG = ASSETS_DIR / "icon.png"
AHK_SCRIPT = APP_DIR / "hotkey_listener.ahk"

# Windows Startup Directory
STARTUP_DIR = pathlib.Path(os.path.expandvars(r"%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"))
STARTUP_SHORTCUT = STARTUP_DIR / "FakeItListener.lnk"
LEGACY_STARTUP_SHORTCUT = STARTUP_DIR / "FakeWindowsUpdateListener.lnk"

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
    "Update Screen": "update",
    "Blue Screen of Death (BSOD)": "bsod"
}
REVERSE_TYPE_MAP = {v: k for k, v in TYPE_MAP.items()}

HOTKEY_PRESETS = [
    ("Ctrl + `", "^`"),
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
    "hotkey": "^`",
    "hotkey_display": "Ctrl + `",
    "speed": "realistic",
    "start_pct": 0,
    "start_on_boot": False,
    "shortcut_only_bg": False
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
            if 'Ctrl' not in mods: mods.append('Ctrl')
        elif plow in ['alt']:
            if 'Alt' not in mods: mods.append('Alt')
        elif plow in ['shift']:
            if 'Shift' not in mods: mods.append('Shift')
        elif plow in ['win', 'windows', 'super']:
            if 'Win' not in mods: mods.append('Win')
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
                # Migration / compatibility with older key
                if "run_on_startup" in data and "start_on_boot" not in data:
                    cfg["start_on_boot"] = data["run_on_startup"]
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
    local_app_data = os.environ.get("LOCALAPPDATA", "")
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        os.path.join(local_app_data, r"Microsoft\Edge\Application\msedge.exe"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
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


def restart_listener():
    stop_listener()
    time.sleep(0.2)
    return start_listener()


def set_startup_shortcut(enable: bool, show_on_boot: bool = True):
    """Configures the Windows Startup shortcut for the listener (optionally showing the screen on boot)."""
    try:
        if enable:
            ahk_exe = find_ahk_executable()
            if not ahk_exe:
                return False, "AutoHotkey executable not found."

            STARTUP_DIR.mkdir(parents=True, exist_ok=True)
            boot_arg = " --boot" if show_on_boot else ""
            desc = "FakeIt Automatic Boot Launch" if show_on_boot else "FakeIt Background Hotkey Listener"
            icon_line = f"$s.IconLocation = '{str(ICON_ICO)}'; " if ICON_ICO.exists() else ""
            ps_cmd = (
                f"$ws = New-Object -ComObject WScript.Shell; "
                f"$s = $ws.CreateShortcut('{str(STARTUP_SHORTCUT)}'); "
                f"$s.TargetPath = '{str(ahk_exe)}'; "
                f"$s.Arguments = [char]34 + '{str(AHK_SCRIPT)}' + [char]34 + '{boot_arg}'; "
                f"$s.WorkingDirectory = '{str(APP_DIR)}'; "
                f"{icon_line}"
                f"$s.Description = '{desc}'; "
                f"$s.Save()"
            )
            subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd], capture_output=True)
            if LEGACY_STARTUP_SHORTCUT.exists():
                LEGACY_STARTUP_SHORTCUT.unlink(missing_ok=True)
            mode_msg = "with boot launch" if show_on_boot else "in background listener-only mode"
            return True, f"Added to Windows Startup {mode_msg}"
        else:
            if STARTUP_SHORTCUT.exists():
                STARTUP_SHORTCUT.unlink(missing_ok=True)
            if LEGACY_STARTUP_SHORTCUT.exists():
                LEGACY_STARTUP_SHORTCUT.unlink(missing_ok=True)
            return True, "Removed from Windows Startup"
    except Exception as e:
        return False, f"Failed updating Startup: {e}"


def launch_screen(os_key=None, type_key=None):
    cfg = load_config()
    sel_os = os_key or cfg.get("selected_os", "win11")
    sel_type = type_key or cfg.get("screen_type", "update")
    speed = cfg.get("speed", "realistic")

    if not INDEX_HTML.exists():
        return False, f"Screen file not found: {INDEX_HTML}"

    browser = find_browser_executable()
    file_url = f"file:///{str(INDEX_HTML).replace(os.sep, '/')}?os={sel_os}&type={sel_type}&speed={speed}"

    # Immediately park cursor offscreen and trigger mouse event so no cursor appears
    try:
        import ctypes
        ctypes.windll.user32.SetCursorPos(10000, 10000)
        ctypes.windll.user32.mouse_event(0x0001, 1, 1, 0, 0)
    except Exception:
        pass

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

        # Threaded cursor reinforcement to clear cursor as window renders
        def _reinforce_cursor_hide():
            import ctypes
            for delay in (0.1, 0.3, 0.7):
                time.sleep(delay)
                try:
                    ctypes.windll.user32.SetCursorPos(10000, 10000)
                    ctypes.windll.user32.mouse_event(0x0001, 1, 1, 0, 0)
                except Exception:
                    pass

        threading.Thread(target=_reinforce_cursor_hide, daemon=True).start()
        return True, "Screen launched!"
    except Exception as e:
        return False, str(e)


# ==============================================================================
# Professional Control Center UI
# ==============================================================================

class ProfessionalApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("FakeIt — Control Center")
        self.geometry("480x615")
        self.resizable(False, False)

        # Apply application icon
        try:
            if ICON_ICO.exists():
                self.iconbitmap(default=str(ICON_ICO))
        except Exception:
            pass
        self._header_icon = None
        try:
            if ICON_PNG.exists():
                full_icon = tk.PhotoImage(file=str(ICON_PNG))
                self.iconphoto(True, full_icon)
                self._window_icon = full_icon
                self._header_icon = full_icon.subsample(8, 8)
        except Exception:
            pass

        # Professional Dark Surface Palette
        self.bg = "#0f0f12"          # Deep obsidian
        self.card_bg = "#18181c"     # Elevated card
        self.border = "#282830"      # Subtle separator
        self.fg = "#fafafa"          # Crisp white text
        self.fg_muted = "#9ca3af"    # Muted secondary text
        self.accent = "#0078d4"      # Windows Fluent Blue
        self.accent_hover = "#1084d8"
        self.green = "#10b981"       # Emerald active indicator

        self.configure(bg=self.bg)

        # Config state
        self.config_data = load_config()

        # Match checkboxes to the active Startup listener chosen by the user (none selected before first interaction)
        if STARTUP_SHORTCUT.exists():
            boot_active = bool(self.config_data.get("start_on_boot", False))
            bg_only_active = bool(self.config_data.get("shortcut_only_bg", False))
            if not boot_active and not bg_only_active:
                bg_only_active = True
        else:
            boot_active = False
            bg_only_active = False

        current_os_key = self.config_data.get("selected_os", "win11")
        current_type_key = self.config_data.get("screen_type", "update")
        self.current_hotkey_disp = self.config_data.get("hotkey_display", "Ctrl + `")
        self.current_hotkey_ahk = self.config_data.get("hotkey", "^`")

        self.os_var = tk.StringVar(value=REVERSE_OS_MAP.get(current_os_key, "Windows 11"))
        self.type_var = tk.StringVar(value=REVERSE_TYPE_MAP.get(current_type_key, "Update Screen"))
        self.hotkey_disp_var = tk.StringVar(value=self.current_hotkey_disp)
        self.boot_var = tk.BooleanVar(value=boot_active)
        self.bg_only_var = tk.BooleanVar(value=bg_only_active)
        self.status_var = tk.StringVar(value="Active")

        self.setup_ttk_styles()
        self.build_ui()

        # Silently ensure the background listener is running
        start_listener()
        self.poll_status()

    def setup_ttk_styles(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except Exception:
            pass

        # Configure professional dark combobox styling
        style.configure(
            "TCombobox",
            fieldbackground="#242429",
            background="#242429",
            foreground="#f4f4f5",
            selectbackground="#0078d4",
            selectforeground="#ffffff",
            padding=6,
            arrowsize=14
        )
        style.map(
            "TCombobox",
            fieldbackground=[("readonly", "#242429")],
            selectbackground=[("readonly", "#242429")],
            selectforeground=[("readonly", "#f4f4f5")]
        )

    def build_ui(self):
        # Outer Padding Container
        container = tk.Frame(self, bg=self.bg, padx=28, pady=24)
        container.pack(fill="both", expand=True)

        # Header Section
        header_frame = tk.Frame(container, bg=self.bg)
        header_frame.pack(fill="x", pady=(0, 16))

        title_row = tk.Frame(header_frame, bg=self.bg)
        title_row.pack(fill="x")

        if self._header_icon is not None:
            lbl_logo = tk.Label(title_row, image=self._header_icon, bg=self.bg)
            lbl_logo.pack(side="left", padx=(0, 8))

        lbl_title = tk.Label(
            title_row,
            text="FakeIt",
            font=("Segoe UI", 16, "bold"),
            fg=self.fg,
            bg=self.bg
        )
        lbl_title.pack(side="left")

        # Status Dot Pill
        self.lbl_status_pill = tk.Label(
            title_row,
            text="● Active",
            font=("Segoe UI", 9, "bold"),
            fg=self.green,
            bg=self.bg
        )
        self.lbl_status_pill.pack(side="right")

        lbl_sub = tk.Label(
            header_frame,
            text="Realistic simulation with cursor hiding & complete keyboard lockdown.",
            font=("Segoe UI", 9),
            fg=self.fg_muted,
            bg=self.bg
        )
        lbl_sub.pack(anchor="w", pady=(3, 0))

        # Main Configuration Card
        card = tk.Frame(container, bg=self.card_bg, padx=20, pady=18, highlightthickness=1, highlightbackground=self.border)
        card.pack(fill="x", pady=(0, 16))

        # 1. Operating System
        tk.Label(
            card,
            text="Operating System:",
            font=("Segoe UI", 9, "bold"),
            fg=self.fg,
            bg=self.card_bg
        ).pack(anchor="w", pady=(0, 4))

        self.combo_os = ttk.Combobox(
            card,
            textvariable=self.os_var,
            values=list(OS_MAP.keys()),
            state="readonly",
            font=("Segoe UI", 10),
            style="TCombobox"
        )
        self.combo_os.pack(fill="x", pady=(0, 12))
        self.combo_os.bind("<<ComboboxSelected>>", self.on_config_change)

        # 2. Screen Mode
        tk.Label(
            card,
            text="Screen Mode:",
            font=("Segoe UI", 9, "bold"),
            fg=self.fg,
            bg=self.card_bg
        ).pack(anchor="w", pady=(0, 4))

        self.combo_type = ttk.Combobox(
            card,
            textvariable=self.type_var,
            values=list(TYPE_MAP.keys()),
            state="readonly",
            font=("Segoe UI", 10),
            style="TCombobox"
        )
        self.combo_type.pack(fill="x", pady=(0, 12))
        self.combo_type.bind("<<ComboboxSelected>>", self.on_config_change)

        # 3. Shortcut Key Dropdown
        tk.Label(
            card,
            text="Toggle Shortcut Key:",
            font=("Segoe UI", 9, "bold"),
            fg=self.fg,
            bg=self.card_bg
        ).pack(anchor="w", pady=(0, 4))

        combo_keys = [p[0] for p in HOTKEY_PRESETS]
        if self.current_hotkey_disp not in [p[0] for p in HOTKEY_PRESETS[:-1]]:
            combo_keys.insert(-1, f"Custom: {self.current_hotkey_disp}")
            self.hotkey_disp_var.set(f"Custom: {self.current_hotkey_disp}")

        self.combo_hotkey = ttk.Combobox(
            card,
            textvariable=self.hotkey_disp_var,
            values=combo_keys,
            state="readonly",
            font=("Segoe UI", 10),
            style="TCombobox"
        )
        self.combo_hotkey.pack(fill="x", pady=(0, 14))
        self.combo_hotkey.bind("<<ComboboxSelected>>", self.on_hotkey_dropdown_selected)

        # Card Divider Line
        sep = tk.Frame(card, bg=self.border, height=1)
        sep.pack(fill="x", pady=(2, 12))

        # 4. Feature: Startup & Background Behavior (two mutually exclusive modes)
        boot_row = tk.Frame(card, bg=self.card_bg)
        boot_row.pack(fill="x", anchor="w")

        self.chk_boot = tk.Checkbutton(
            boot_row,
            text="Start on boot (stays in background)",
            variable=self.boot_var,
            font=("Segoe UI", 10, "bold"),
            fg=self.fg,
            bg=self.card_bg,
            activebackground=self.card_bg,
            activeforeground=self.fg,
            selectcolor=self.bg,
            command=self.on_boot_toggle,
            cursor="hand2"
        )
        self.chk_boot.pack(anchor="w")

        lbl_boot_help = tk.Label(
            card,
            text="Launches the fake screen in fullscreen lockdown on Windows boot and stays in the background.",
            font=("Segoe UI", 8),
            fg=self.fg_muted,
            bg=self.card_bg,
            wraplength=380,
            justify="left"
        )
        lbl_boot_help.pack(anchor="w", padx=(24, 0), pady=(0, 8))

        bg_row = tk.Frame(card, bg=self.card_bg)
        bg_row.pack(fill="x", anchor="w")

        self.chk_bg_only = tk.Checkbutton(
            bg_row,
            text="Shortcut trigger only (stays in background)",
            variable=self.bg_only_var,
            font=("Segoe UI", 10, "bold"),
            fg=self.fg,
            bg=self.card_bg,
            activebackground=self.card_bg,
            activeforeground=self.fg,
            selectcolor=self.bg,
            command=self.on_bg_only_toggle,
            cursor="hand2"
        )
        self.chk_bg_only.pack(anchor="w")

        lbl_bg_help = tk.Label(
            card,
            text="Starts the listener silently in the background on boot — won't show the screen until you press your shortcut key.",
            font=("Segoe UI", 8),
            fg=self.fg_muted,
            bg=self.card_bg,
            wraplength=380,
            justify="left"
        )
        lbl_bg_help.pack(anchor="w", padx=(24, 0), pady=(0, 2))

        # Primary Action Button
        self.btn_preview = tk.Button(
            container,
            text="▶   Preview Screen Now",
            font=("Segoe UI", 10, "bold"),
            bg=self.accent,
            fg="#ffffff",
            activebackground=self.accent_hover,
            activeforeground="#ffffff",
            relief="flat",
            pady=10,
            cursor="hand2",
            command=self.on_preview_screen
        )
        self.btn_preview.pack(fill="x", pady=(2, 14))

        # Footer Status Note
        self.lbl_hint = tk.Label(
            container,
            text=f"Press {self.current_hotkey_disp} to Show / Hide screen  •  All input locked while active",
            font=("Segoe UI", 8),
            fg=self.fg_muted,
            bg=self.bg,
            justify="center"
        )
        self.lbl_hint.pack(side="bottom")

    def on_hotkey_dropdown_selected(self, event=None):
        selected = self.combo_hotkey.get()

        if selected == "Custom Key...":
            custom_input = simpledialog.askstring(
                "Custom Shortcut Key",
                "Enter your custom key combination:\n(e.g., 'Ctrl+Alt+K', 'Ctrl+Shift+F10', 'Ctrl+`', or 'F8')",
                parent=self
            )
            if custom_input:
                disp, ahk = parse_shortcut(custom_input)
                if disp and ahk:
                    self.current_hotkey_disp = disp
                    self.current_hotkey_ahk = ahk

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
                    messagebox.showinfo("Custom Key Saved", f"Shortcut key updated to:\n{disp}")
                else:
                    messagebox.showerror("Invalid Shortcut", "Could not parse shortcut.\nPlease try formats like 'Ctrl+Alt+K' or 'F8'.")
                    self.combo_hotkey.set(self.current_hotkey_disp)
            else:
                self.combo_hotkey.set(self.current_hotkey_disp)
        else:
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
            text=f"Press {self.current_hotkey_disp} to Show / Hide screen  •  All input locked while active"
        )

        # Silently restart listener to apply new key immediately
        restart_listener()

    def on_config_change(self, event=None):
        os_key = OS_MAP.get(self.os_var.get(), "win11")
        type_key = TYPE_MAP.get(self.type_var.get(), "update")
        cfg = load_config()
        cfg["selected_os"] = os_key
        cfg["screen_type"] = type_key
        save_config(cfg)

    def _set_mode_loading(self, busy: bool):
        self._mode_busy = busy
        if busy:
            self.chk_boot.config(state="disabled", cursor="no")
            self.chk_bg_only.config(state="disabled", cursor="no")
            self.config(cursor="no")
            self._anim_step = 0
            self._animate_saving()
        else:
            self.chk_boot.config(state="normal", cursor="hand2")
            self.chk_bg_only.config(state="normal", cursor="hand2")
            self.config(cursor="")
            is_running, _ = get_listener_status()
            if is_running:
                self.lbl_status_pill.config(text="● Active", fg=self.green)
            else:
                self.lbl_status_pill.config(text="○ Inactive", fg=self.fg_muted)

    def _animate_saving(self):
        if not getattr(self, "_mode_busy", False):
            return
        dots = "." * ((self._anim_step % 3) + 1)
        self.lbl_status_pill.config(text=f"● Saving{dots}", fg=self.accent)
        self._anim_step += 1
        self.after(220, self._animate_saving)

    def _apply_startup_mode_async(self, enable_shortcut: bool, show_on_boot: bool, title: str, message: str):
        if getattr(self, "_mode_busy", False):
            return
        self._set_mode_loading(True)

        def _worker():
            ok, msg = set_startup_shortcut(enable_shortcut, show_on_boot=show_on_boot)
            if enable_shortcut:
                start_listener()

            def _done():
                self._set_mode_loading(False)
                if ok and title and message:
                    messagebox.showinfo(title, message)

            self.after(0, _done)

        threading.Thread(target=_worker, daemon=True).start()

    def on_boot_toggle(self):
        if getattr(self, "_mode_busy", False):
            return
        enabled = self.boot_var.get()
        if enabled:
            self.bg_only_var.set(False)
        else:
            self.bg_only_var.set(True)

        cfg = load_config()
        cfg["start_on_boot"] = enabled
        cfg["shortcut_only_bg"] = not enabled
        save_config(cfg)

        if enabled:
            self._apply_startup_mode_async(
                True,
                True,
                "Boot Launch Enabled",
                "Start on boot is enabled!\nThe fake update screen will appear on Windows boot and stay running in the background.\n\nPress your shortcut key anytime to show or hide the screen."
            )
        else:
            self._apply_startup_mode_async(
                True,
                False,
                "Shortcut-Only Mode Enabled",
                "The listener will start silently in the background on boot and won't show the screen until you press your shortcut key."
            )

    def on_bg_only_toggle(self):
        if getattr(self, "_mode_busy", False):
            return
        enabled = self.bg_only_var.get()
        if enabled:
            self.boot_var.set(False)
            cfg = load_config()
            cfg["start_on_boot"] = False
            cfg["shortcut_only_bg"] = True
            save_config(cfg)

            self._apply_startup_mode_async(
                True,
                False,
                "Shortcut-Only Mode Enabled",
                "The listener will start silently in the background on boot and won't show the screen until you press your shortcut key."
            )
        else:
            cfg = load_config()
            cfg["shortcut_only_bg"] = False
            save_config(cfg)
            if not self.boot_var.get():
                self._apply_startup_mode_async(False, False, "", "")

    def on_preview_screen(self):
        self.on_config_change()
        os_key = OS_MAP.get(self.os_var.get(), "win11")
        type_key = TYPE_MAP.get(self.type_var.get(), "update")
        launch_screen(os_key, type_key)

    def poll_status(self):
        if getattr(self, "_mode_busy", False):
            self.after(2000, self.poll_status)
            return
        is_running, pid = get_listener_status()
        if is_running:
            self.lbl_status_pill.config(text="● Active", fg=self.green)
        else:
            # Auto-revive background listener if it stopped
            start_listener()
            is_running, _ = get_listener_status()
            if is_running:
                self.lbl_status_pill.config(text="● Active", fg=self.green)
            else:
                self.lbl_status_pill.config(text="○ Inactive", fg=self.fg_muted)

        self.after(2000, self.poll_status)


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

    app = ProfessionalApp()
    app.mainloop()


if __name__ == "__main__":
    main()
