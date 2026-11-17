import os
import sys
import json
import pathlib
import subprocess
import tkinter as tk
from tkinter import ttk

APP_DIR = pathlib.Path(__file__).parent.resolve()
CONFIG_FILE = APP_DIR / "config.json"

def load_config():
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

OS_MAP = {"Windows 11": "win11", "Windows 10": "win10", "Windows 7": "win7", "Windows XP": "winxp"}

TYPE_MAP = {"Windows Update": "update", "Blue Screen Error (BSOD)": "bsod"}

PID_FILE = APP_DIR / "ahk_listener.pid"
def is_running():
    return PID_FILE.exists()

STARTUP_DIR = pathlib.Path(os.path.expandvars(r"%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"))
STARTUP_SHORTCUT = STARTUP_DIR / "FakeWindowsUpdateListener.lnk"
