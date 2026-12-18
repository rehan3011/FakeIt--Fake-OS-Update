<div align="center">

# 🖥️ FakeIt

**A modern desktop utility to simulate realistic OS update screens and crash (BSOD) screens across major operating systems — with global hotkey toggling, instant cursor hiding, and keyboard lockdown.**

![Platform](https://img.shields.io/badge/Platform-Windows%2010%20%2F%2011-0078D4?style=flat-square&logo=windows&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.x-3776AB?style=flat-square&logo=python&logoColor=white)
![AutoHotkey](https://img.shields.io/badge/AutoHotkey-v2.0-334455?style=flat-square&logo=autohotkey&logoColor=white)
![UI](https://img.shields.io/badge/UI-Tkinter%20%2B%20Kiosk%20Web-2EA44F?style=flat-square)
[![Latest Release](https://img.shields.io/github/v/release/rehan3011/Fake-OS-Update?style=flat-square&label=Release&color=blue)](https://github.com/rehan3011/Fake-OS-Update/releases/latest)

[Download](#-download) • [Features](#-features) • [Supported Systems](#-supported-operating-systems) • [Installation](#-installation) • [Usage](#-usage) • [Project Structure](#-project-structure) • [Disclaimer](#-disclaimer)

</div>

---

## ⬇️ Download

Want to run it without installing Python? Grab the latest Windows build from **[GitHub Releases](https://github.com/rehan3011/Fake-OS-Update/releases/latest)**:

- **`FakeIt-Portable.exe`** — Single-file portable executable (just download and run).
- **`FakeIt-win64.zip`** — Folder-based build (extract and run `FakeIt.exe`).

> Windows SmartScreen may show an "Unknown publisher" prompt for unsigned builds — click **More info → Run anyway** if you trust the download.

---

## ✨ Features

- **Control Center GUI** — Clean desktop interface built with Tkinter to configure the OS theme, screen mode, hotkey, and startup behavior.
- **8 Operating System Themes** — Authentic full-screen update and crash simulations styled after Windows, macOS, Linux, ChromeOS, and Android.
- **Global Hotkey Toggle** — Press your shortcut anywhere in Windows to trigger or dismiss the screen instantly:
  - **1st Press:** Launches fullscreen kiosk mode, hides the Windows Taskbar and mouse cursor, and suppresses keyboard input (including `Esc`, `Alt+Tab`, `Alt+F4`, and `Win`).
  - **2nd Press:** Immediately closes the screen and restores the taskbar, cursor, and normal keyboard input.
- **Instant Cursor Hiding** — Parks the pointer off-screen and temporarily replaces system cursors via `SetSystemCursor`, restoring them automatically on exit.
- **Custom Shortcuts** — Choose from built-in presets or define any custom key combination (e.g., `Ctrl+Alt+K`, `F8`).
- **Optional Boot Launch** — Enable **"Start as soon as the system boots"** to install a Windows Startup shortcut that launches the listener automatically on login.
- **Silent Background Mode** — Runs quietly via `LaunchSilently.vbs` and the bundled AutoHotkey v2 runtime with no lingering console window.

---

## 🎨 Supported Operating Systems

| Operating System | Identifier | Modes |
| :--- | :---: | :--- |
| Windows 11 | `win11` | Update Screen / BSOD |
| Windows 10 | `win10` | Update Screen / BSOD |
| Windows 7 | `win7` | Update Screen / BSOD |
| Windows XP | `winxp` | Update Screen / BSOD |
| macOS (Apple) | `macos` | Update Screen / BSOD |
| Ubuntu 22.04 LTS | `ubuntu` | Update Screen / BSOD |
| ChromeOS | `chromeos` | Update Screen / BSOD |
| Android System | `android` | Update Screen / BSOD |

---

## 📋 Requirements

- **OS:** Windows 10 or Windows 11
- **Python:** Python 3.x (with Tkinter, included by default in the standard Windows installer) added to `PATH`
- **Browser:** Microsoft Edge or Google Chrome (used for borderless fullscreen kiosk rendering)
- **AutoHotkey v2:** Bundled at `bin/AutoHotkey64.exe` — no separate install required

---

## 🚀 Installation

### 1. Clone the Repository

```powershell
git clone https://github.com/rehan3011/Fake-OS-Update.git
cd Fake-OS-Update
```

### 2. Verify Python Is Available

```powershell
python --version
```

No external `pip` packages are required — the Control Center uses only Python's standard library.

### 3. (Optional) Create a Desktop Shortcut

Double-click `Create_Desktop_Shortcut.bat` to place a **FakeIt** shortcut on your Desktop that launches the app silently.

---

## 💻 Usage

### Launch the Control Center

| Method | How to Run |
| :--- | :--- |
| **Desktop Shortcut** | Double-click `FakeIt.lnk` (after running `Create_Desktop_Shortcut.bat`) |
| **Silent Launcher** | Double-click `LaunchSilently.vbs` (no console window) |
| **Batch Launcher** | Double-click `FakeIt.bat` |
| **Command Line** | `python app.py` |

### Direct CLI Launch

You can also open a specific screen directly from the terminal:

```powershell
python app.py                        # Open the Control Center
python app.py --launch win11 update  # Launch Windows 11 update screen
python app.py --launch macos update  # Launch macOS update screen
python app.py --launch win11 bsod    # Launch Windows 11 BSOD screen
```

### Default Hotkey Presets

The Control Center supports these presets out of the box, plus **Custom Key...** for any combination:

| Shortcut | AHK Binding |
| :--- | :---: |
| ``Ctrl + ` `` *(default)* | `` ^` `` |
| `Ctrl + Alt + U` | `^!u` |
| `Ctrl + Shift + U` | `^+u` |
| `Ctrl + Alt + W` | `^!w` |
| `Win + Ctrl + U` | `#^u` |
| `F9` / `F12` | `F9` / `F12` |

---

## ⚙️ Configuration

Settings are stored in `config.json` and updated automatically when you use the Control Center:

```json
{
  "selected_os": "win11",
  "screen_type": "update",
  "hotkey": "^`",
  "hotkey_display": "Ctrl + `",
  "speed": "realistic",
  "start_pct": 0,
  "start_on_boot": false
}
```

---

## 📁 Project Structure

```text
Fake-OS-Update/
├── bin/
│   └── AutoHotkey64.exe          # Bundled AutoHotkey v2 runtime
├── screens/
│   ├── index.html                # Fullscreen OS update & BSOD renderer
│   └── assets/                   # OS logos and background images
├── app.py                        # Control Center GUI & CLI launcher
├── config.json                   # Persisted user preferences
├── Create_Desktop_Shortcut.bat   # Wrapper to create a Desktop shortcut
├── create_shortcut.ps1           # PowerShell shortcut generator
├── FakeIt.bat                    # Console launcher with Python check
├── hotkey_listener.ahk           # Global hotkey, cursor & lockdown service
├── LaunchSilently.vbs            # Windowless VBScript launcher
└── README.md
```

---

## 🛠️ How It Works

1. `app.py` provides the Control Center UI, writes preferences to `config.json`, manages the optional Windows Startup shortcut, and starts/reloads the background listener.
2. `hotkey_listener.ahk` runs via the bundled `bin/AutoHotkey64.exe`, listens for the configured global shortcut, hides the taskbar and system cursor, and suppresses keyboard input while active.
3. `screens/index.html` renders the selected OS update animation or crash screen in Edge/Chrome kiosk mode.
4. Pressing the hotkey again (or exiting the listener from the system tray) restores the taskbar, cursor, and keyboard input.

---

## ⚠️ Disclaimer

This project is intended for **harmless pranks, demonstrations, UI showcases, and testing**. Always use it responsibly and on machines you own or have permission to use. Pressing the configured global hotkey (default: ``Ctrl + ` ``) immediately exits the screen and restores normal control.
