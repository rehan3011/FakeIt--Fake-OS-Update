# Fake Windows Update - Minimal Control Center

A simple and minimal application to display fake Windows update screens or blue screen errors, with an AutoHotkey background listener triggered globally via keyboard shortcut, and an option to run automatically on Windows startup.

---

## ✨ Features & Interface

- **Simple & Minimal UI:**
  - **OS Version Dropdown:** Select between `Windows 11`, `Windows 10`, `Windows 7`, `Windows XP`, `macOS (Apple)`, `Ubuntu 22.04 LTS`, `ChromeOS`, or `Android System`.
  - **Screen Type Dropdown:** Select between `Windows Update` (realistic update progression) or `Blue Screen Error (BSOD)` (authentic crash screen).
  - **Shortcut Key Dropdown:** Select preset key combinations (`Ctrl + Alt + U`, `Ctrl + Shift + U`, `Ctrl + Alt + W`, `Win + Ctrl + U`, `F9`, `F12`) or choose **`Custom Key...`** at the end of the dropdown to set your own custom combination (e.g. `Ctrl+Alt+K` or `F8`).
  - **"Run on Windows start" Tickbox:** When enabled, automatically installs the AutoHotkey background listener shortcut into your Windows Startup folder (`%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup`), ensuring the global shortcut is active immediately whenever the system boots.
  - **Listener Status & Controls:** Minimal indicator showing whether the background listener is Active or Stopped, with a one-click toggle button and a screen preview button.

- **Background Keyboard Trigger (Lockdown Toggle Mode):**
  - Press <kbd>Ctrl</kbd> + <kbd>Alt</kbd> + <kbd>U</kbd> anywhere in Windows:
    - **First Press:** Activates the authentic fullscreen update/BSOD screen, hides the Windows Taskbar, hides the mouse cursor, and locks down the keyboard (all other keys like <kbd>Esc</kbd>, <kbd>Alt</kbd>+<kbd>Tab</kbd>, <kbd>Alt</kbd>+<kbd>F4</kbd>, <kbd>Windows</kbd> key, etc. are disabled).
    - **Second Press:** Instantly dismisses the fake screen, restores the taskbar, mouse cursor, and keyboard input.
    - **Press Again:** Re-activates the screen anytime.

---

## 🚀 How to Launch the Application

- **Desktop Shortcut:** Double-click `Fake Windows Update.lnk` on your Desktop.
- **Silent Launcher:** Double-click `LaunchSilently.vbs` (runs without opening a command prompt).
- **Batch Launcher:** Double-click `FakeWindowsUpdate.bat`.
- **Command Line:**
  ```powershell
  python app.py                # Opens the minimal GUI
  python app.py --start        # Starts background AHK listener
  python app.py --stop         # Stops background AHK listener
  python app.py --status       # Checks listener status
  python app.py --launch win11 update # Directly launches Windows 11 update
  python app.py --launch win11 bsod   # Directly launches Windows 11 BSOD
  ```
