# Fake OS Update — Professional Control Center

A sleek, professional desktop application to simulate authentic OS update screens and crash errors across major operating systems, with global shortcut triggering, complete keyboard lockdown, instant cursor hiding, and automated boot launch.

---

## ✨ Features & Interface

- **Professional Control Center:**
  - **Operating System Dropdown:** Select between `Windows 11`, `Windows 10`, `Windows 7`, `Windows XP`, `macOS (Apple)`, `Ubuntu 22.04 LTS`, `ChromeOS`, or `Android System`.
  - **Screen Mode Dropdown:** Select between `Update Screen` (realistic update progression) or `Blue Screen of Death (BSOD)` (authentic crash screen).
  - **Toggle Shortcut Key Dropdown:** Select standard preset combinations (`Ctrl + \``, `Ctrl + Alt + U`, `Ctrl + Shift + U`, `Ctrl + Alt + W`, `Win + Ctrl + U`, `F9`, `F12`) or choose **`Custom Key...`** at the end of the menu to bind any custom shortcut (e.g. `Ctrl+Alt+K` or `F8`).
  - **"Start as soon as the system boots" Option:** When enabled, the application installs a boot launch shortcut in the Windows Startup directory (`%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup`), automatically launching the fullscreen fake update screen in full lockdown as soon as the system boots up.
  - **Seamless Background Service:** The background listener runs quietly and automatically without requiring manual start/stop toggling.
  - **Instant Cursor Hiding:** Zero visible cursor upon launch. Hardware-level pointer repositioning and `SetSystemCursor` ensure no cursor appears at any time while the screen is active.

- **Global Shortcut Trigger & Total Lockdown:**
  - Press your configured shortcut key anywhere in Windows:
    - **First Press:** Activates the authentic fullscreen update/BSOD screen, hides the Windows Taskbar, hides the mouse cursor, and completely locks down keyboard input (all keys including <kbd>Esc</kbd>, <kbd>Alt</kbd>+<kbd>Tab</kbd>, <kbd>Alt</kbd>+<kbd>F4</kbd>, <kbd>Windows</kbd> key, etc. are suppressed).
    - **Second Press:** Instantly dismisses the fake screen, restores the taskbar, mouse cursor, and normal keyboard input.

---

## 🚀 How to Launch the Application

- **Desktop Shortcut:** Double-click `Fake Windows Update.lnk` on your Desktop.
- **Silent Launcher:** Double-click `LaunchSilently.vbs` (runs without opening a command prompt).
- **Batch Launcher:** Double-click `FakeWindowsUpdate.bat`.
- **Command Line:**
  ```powershell
  python app.py                       # Opens the professional Control Center
  python app.py --launch win11 update # Directly launches Windows 11 update
  python app.py --launch macos update # Directly launches macOS update
  python app.py --launch win11 bsod   # Directly launches Windows 11 BSOD
  ```
