#Requires AutoHotkey v2.0
#SingleInstance Force

; ==============================================================================
; Fake Windows Update - AutoHotkey Background Listener (AHK v2)
; Reference implementation: Toggle on shortcut, hide taskbar, hide mouse cursor,
; and disable all keys except the trigger shortcut when the screen is active.
; ==============================================================================

ConfigFile := A_ScriptDir . "\config.json"
PidFile := A_ScriptDir . "\ahk_listener.pid"
Global Toggle := 0

; Record PID for Control Center App
try {
    if FileExist(PidFile)
        FileDelete(PidFile)
}
currentPid := DllCall("GetCurrentProcessId", "UInt")
try {
    FileAppend(String(currentPid), PidFile, "UTF-8")
}

; Cleanup on exit - always restore cursor, taskbar and input
OnExit(CleanExit)
CleanExit(ExitReason, ExitCode) {
    global PidFile
    try BlockInput("Off")
    DllCall("ShowCursor", "Int", 1)
    try WinShow("ahk_class Shell_TrayWnd")
    try {
        if FileExist(PidFile)
            FileDelete(PidFile)
    }
}

; Setup System Tray Menu
A_IconTip := "Fake Windows Update Background Listener"
Tray := A_TrayMenu
Tray.Delete()
Tray.Add("Toggle Fake Screen", (*) => ToggleFakeScreen())
Tray.Add()
Tray.Add("Exit Background Listener", (*) => ExitApp())

; Locate Edge or Chrome browser for fullscreen kiosk mode
FindBrowser() {
    localAppData := EnvGet("LOCALAPPDATA")
    paths := [
        "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        "C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        localAppData . "\Microsoft\Edge\Application\msedge.exe",
        "C:\Program Files\Google\Chrome\Application\chrome.exe",
        "C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"
    ]
    for p in paths {
        if (p != "" && FileExist(p))
            return p
    }
    return ""
}

; Helper to read string from config.json
ReadConfigVal(key, defaultVal) {
    global ConfigFile
    if !FileExist(ConfigFile)
        return defaultVal
    try {
        content := FileRead(ConfigFile, "UTF-8")
        pattern := '"' . key . '"\s*:\s*"([^"]+)"'
        if RegExMatch(content, pattern, &m)
            return m[1]
    }
    return defaultVal
}

ReadConfigInt(key, defaultVal) {
    global ConfigFile
    if !FileExist(ConfigFile)
        return defaultVal
    try {
        content := FileRead(ConfigFile, "UTF-8")
        pattern := '"' . key . '"\s*:\s*(\d+)'
        if RegExMatch(content, pattern, &m)
            return Integer(m[1])
    }
    return defaultVal
}

; Launch the fullscreen fake update screen
LaunchFakeScreen() {
    os := ReadConfigVal("selected_os", "win11")
    screenType := ReadConfigVal("screen_type", "update")
    speed := ReadConfigVal("speed", "realistic")
    startPct := ReadConfigInt("start_pct", 0)
    browser := FindBrowser()
    
    htmlPath := A_ScriptDir . "\screens\index.html"
    fileUrl := "file:///" . StrReplace(htmlPath, "\", "/") . "?os=" . os . "&type=" . screenType . "&speed=" . speed . "&start=" . startPct

    if (browser != "") {
        cmd := '"' . browser . '" --app="' . fileUrl . '" --kiosk --edge-kiosk-type=fullscreen --no-first-run --disable-pinch'
        Run(cmd)
    } else {
        Run(fileUrl)
    }
}

; Main toggle function: shows or hides fake screen, hides/restores cursor and taskbar
ToggleFakeScreen(*) {
    global Toggle
    Toggle := !Toggle
    SetTitleMatchMode(2)

    if (Toggle) {
        ; --- ACTIVATE FAKE UPDATE SCREEN ---
        ; Hide Windows Taskbar and Cursor
        try WinHide("ahk_class Shell_TrayWnd")
        DllCall("ShowCursor", "Int", 0)

        ; Launch screen
        LaunchFakeScreen()

        ; Block standard input (requires admin for system-level, hook covers the rest)
        try BlockInput("On")
    } else {
        ; --- RESTORE NORMAL SYSTEM STATE ---
        try BlockInput("Off")
        DllCall("ShowCursor", "Int", 1)
        try WinShow("ahk_class Shell_TrayWnd")

        ; Close fake screen window
        for title in ["Fake OS Update", "Fake Windows Update"] {
            if WinExist(title) {
                WinClose(title)
                if !WinWaitClose(title, , 0.5) {
                    try WinKill(title)
                }
            }
        }
    }
}

; Register User's Hotkey
global ActiveHotkey := ReadConfigVal("hotkey", "^!u")
try {
    Hotkey(ActiveHotkey, ToggleFakeScreen, "On")
} catch {
    ActiveHotkey := "^!u"
    try {
        Hotkey(ActiveHotkey, ToggleFakeScreen, "On")
    }
}

; Setup dynamic key lockdown for all other keys while screen is active
SetupKeyLockdown(activeKey) {
    HotIf((*) => Toggle)
    baseKey := RegExReplace(activeKey, "[#!^+]", "")
    keysToBlock := [
        "a","b","c","d","e","f","g","h","i","j","k","l","m","n","o","p","q","r","s","t","u","v","w","x","y","z",
        "0","1","2","3","4","5","6","7","8","9",
        "Space","Enter","Tab","BS","Del","Ins","Home","End","PgUp","PgDn",
        "Up","Down","Left","Right",
        "F1","F2","F3","F4","F5","F6","F7","F8","F9","F10","F11","F12",
        "LWin","RWin","AppsKey","PrintScreen","ScrollLock","Pause"
    ]
    for k in keysToBlock {
        if (StrLower(k) != StrLower(baseKey)) {
            try Hotkey("*" . k, (*) => 0, "On")
        }
    }
    combos := ["!Tab", "!F4", "^Esc", "+^Esc", "!Esc", "!Space"]
    for c in combos {
        try Hotkey(c, (*) => 0, "On")
    }
    HotIf()
}

SetupKeyLockdown(ActiveHotkey)

; Static lockdown fallback section
#HotIf Toggle
LWin::return
RWin::return
!Tab::return
!F4::return
^Esc::return
+^Esc::return
!Esc::return
!Space::return
Space::return
Enter::return
; Press Esc anytime while fake screen is active to exit cleanly
Esc::
{
    ToggleFakeScreen()
}
#HotIf
