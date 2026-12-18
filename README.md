<div align="center">

<img src="assets/logo.png" alt="FakeIt Logo" width="160" />

# FakeIt

**Simulate realistic OS update and BSOD screens with one hotkey — featuring instant cursor hiding and full keyboard lockdown.**

![Platform](https://img.shields.io/badge/Windows-10%20%2F%2011-0078D4?style=flat-square&logo=windows&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.x-3776AB?style=flat-square&logo=python&logoColor=white)
![AutoHotkey](https://img.shields.io/badge/AutoHotkey-v2.0-334455?style=flat-square&logo=autohotkey&logoColor=white)
[![Release](https://img.shields.io/github/v/release/rehan3011/Fake-OS-Update?style=flat-square&label=Download&color=2EA44F)](https://github.com/rehan3011/Fake-OS-Update/releases/latest)

</div>

---

##  Preview


https://github.com/user-attachments/assets/ec8aa6c3-9224-4678-b25c-e83230d73943

##  Download

Download directly from **[GitHub Releases](https://github.com/rehan3011/Fake-OS-Update/releases/latest)** — no Python required:

- **`FakeIt-Portable.exe`** — Single-file portable app (download & run).
- **`FakeIt-win64.zip`** — Folder build (extract & run `FakeIt.exe`).

> If Windows SmartScreen appears, click **More info → Run anyway**.

---

##  Quick Start (From Source)

Requires **Windows 10/11**, **Python 3.x** (with Tkinter), and **Edge/Chrome**. AutoHotkey v2 is bundled in `bin/`.

```powershell
git clone https://github.com/rehan3011/Fake-OS-Update.git
cd Fake-OS-Update
python app.py
```

You can also launch with `LaunchSilently.vbs` (no console) or `FakeIt.bat`, or run `Create_Desktop_Shortcut.bat` for a desktop shortcut.

---

##  Key Features

- **8 OS Themes:** Windows 11, 10, 7, XP, macOS, Ubuntu 22.04 LTS, ChromeOS, and Android — each with **Update** and **BSOD** modes.
- **Global Hotkey Toggle:** Default ``Ctrl + ` `` (customizable). First press activates fullscreen lockdown, hides the taskbar and cursor, and blocks keyboard input; second press restores everything.
- **Two Background Modes:**
  - **Start on boot (stays in background)** — launches automatically on Windows startup.
  - **Shortcut trigger only (stays in background)** — waits silently until triggered by your hotkey.

---

## ⚠️ Disclaimer

For harmless pranks, demos, and UI testing only. Use responsibly. Press your configured hotkey (default: ``Ctrl + ` ``) to exit immediately.
