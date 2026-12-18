#Requires AutoHotkey v2.0
#SingleInstance Force

; ==============================================================================
; FakeIt - AutoHotkey Background Listener (AHK v2)
; Handles global hotkey toggle, complete cursor hiding via SetSystemCursor,
; taskbar suppression, startup boot launch, and total keyboard lockdown.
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

; System-wide cursor hiding & restoration
SystemCursor(state := true) {
    static hBlank := 0
    static cursors := [32512, 32513, 32514, 32515, 32516, 32642, 32643, 32644, 32645, 32646, 32648, 32649, 32650]
    if (state) {
        ; Immediately park cursor offscreen to bottom-right corner
        try DllCall("SetCursorPos", "Int", 10000, "Int", 10000)
        try DllCall("mouse_event", "UInt", 0x0001, "UInt", 1, "UInt", 1, "UInt", 0, "Ptr", 0)

        ; Replace all standard Windows system cursors with 100% blank transparent cursors
        if !hBlank {
            andMask := Buffer(128, 0xFF)
            xorMask := Buffer(128, 0)
            hBlank := DllCall("CreateCursor", "Ptr", 0, "Int", 0, "Int", 0, "Int", 32, "Int", 32, "Ptr", andMask.Ptr, "Ptr", xorMask.Ptr, "Ptr")
        }
        for id in cursors {
            hCopy := DllCall("CopyImage", "Ptr", hBlank, "UInt", 2, "Int", 0, "Int", 0, "UInt", 0, "Ptr")
            DllCall("SetSystemCursor", "Ptr", hCopy, "UInt", id)
        }
    } else {
        ; Restore normal system cursors
        DllCall("SystemParametersInfo", "UInt", 0x0057, "UInt", 0, "Ptr", 0, "UInt", 0)
        ; Re-center cursor on screen
        try DllCall("SetCursorPos", "Int", A_ScreenWidth // 2, "Int", A_ScreenHeight // 2)
        try DllCall("mouse_event", "UInt", 0x0001, "UInt", 1, "UInt", 1, "UInt", 0, "Ptr", 0)
    }
}

; Cleanup on exit - always restore cursor, taskbar and input
OnExit(CleanExit)
CleanExit(ExitReason, ExitCode) {
    global PidFile
    try BlockInput("Off")
    SystemCursor(false)
    DllCall("ShowCursor", "Int", 1)
    try WinShow("ahk_class Shell_TrayWnd")
    try {
        if FileExist(PidFile)
            FileDelete(PidFile)
    }
}

; Setup System Tray Menu
A_IconTip := "FakeIt Background Listener"
if FileExist(A_ScriptDir . "\assets\icon.ico") {
    try TraySetIcon(A_ScriptDir . "\assets\icon.ico")
}
Tray := A_TrayMenu
Tray.Delete()
Tray.Add("Toggle Fake Screen", (*) => ToggleFakeScreen())
Tray.Add()
Tray.Add("Exit", (*) => ExitApp())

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

ReadConfigBool(key, defaultVal := false) {
    global ConfigFile
    if !FileExist(ConfigFile)
        return defaultVal
    try {
        content := FileRead(ConfigFile, "UTF-8")
        pattern := '"' . key . '"\s*:\s*(true|false)'
        if RegExMatch(content, pattern, &m)
            return (m[1] = "true")
    }
    return defaultVal
}

Global FakeScreenPid := 0
Global LastToggleTick := 0
Global ScreenTitleMarker := "__AGY_FAKEIT_SCREEN__"

; Check whether a fake update screen window is currently open
IsFakeScreenOpen() {
    global ScreenTitleMarker
    prevMode := A_TitleMatchMode
    SetTitleMatchMode(2) ; Substring match (Edge/Chrome append " - Microsoft Edge" / " - Google Chrome")
    found := WinExist(ScreenTitleMarker) || WinExist("__AGY_FAKE_OS_UPDATE_SCREEN__")
    SetTitleMatchMode(prevMode)
    return found ? true : false
}

; Safely close ONLY the fake update screen window(s) without touching any other apps
CloseFakeScreen() {
    global FakeScreenPid, ScreenTitleMarker

    prevMode := A_TitleMatchMode
    SetTitleMatchMode(2) ; Substring match so "- Microsoft Edge" / "- Google Chrome" titles match

    for marker in [ScreenTitleMarker, "__AGY_FAKE_OS_UPDATE_SCREEN__"] {
        while (hWnd := WinExist(marker)) {
            try PostMessage(0x0010, 0, 0, , hWnd) ; WM_CLOSE
            if !WinWaitClose(hWnd, , 0.5) {
                try WinClose(hWnd)
                if !WinWaitClose(hWnd, , 0.3) {
                    try WinKill(hWnd)
                }
            }
        }
    }

    SetTitleMatchMode(prevMode)

    ; Terminate the recorded browser process PID if still running
    if (FakeScreenPid > 0) {
        try ProcessClose(FakeScreenPid)
        FakeScreenPid := 0
    }
}

; Launch the fullscreen fake update screen
LaunchFakeScreen() {
    global FakeScreenPid
    ; Never launch a duplicate screen if one is already open
    if IsFakeScreenOpen()
        return

    os := ReadConfigVal("selected_os", "win11")
    screenType := ReadConfigVal("screen_type", "update")
    speed := ReadConfigVal("speed", "realistic")
    startPct := ReadConfigInt("start_pct", 0)
    browser := FindBrowser()
    
    htmlPath := A_ScriptDir . "\screens\index.html"
    if !FileExist(htmlPath) {
        MsgBox("Screen file not found:`n" . htmlPath, "FakeIt", 16)
        return
    }
    fileUrl := "file:///" . StrReplace(htmlPath, "\", "/") . "?os=" . os . "&type=" . screenType . "&speed=" . speed . "&start=" . startPct

    FakeScreenPid := 0
    if (browser != "") {
        cmd := '"' . browser . '" --app="' . fileUrl . '" --kiosk --edge-kiosk-type=fullscreen --no-first-run --disable-pinch'
        try Run(cmd, , , &FakeScreenPid)
    } else {
        try Run(fileUrl, , , &FakeScreenPid)
    }
}

; Main toggle function: shows or hides fake screen, hides/restores cursor and taskbar
ToggleFakeScreen(*) {
    global Toggle, LastToggleTick

    ; Debounce rapid duplicate hotkey triggers
    now := A_TickCount
    if (LastToggleTick > 0 && (now - LastToggleTick) < 400)
        return
    LastToggleTick := now

    ; Decide based on actual window state as well as Toggle so state never drifts
    shouldClose := Toggle || IsFakeScreenOpen()

    if (!shouldClose) {
        Toggle := 1
        ; --- ACTIVATE FAKE UPDATE SCREEN ---
        ; Hide Windows Taskbar and Cursor completely
        try WinHide("ahk_class Shell_TrayWnd")
        SystemCursor(true)

        ; Launch screen
        LaunchFakeScreen()

        ; Reinforce cursor hiding across initial window rendering delays
        SetTimer(() => SystemCursor(true), -80)
        SetTimer(() => SystemCursor(true), -250)
        SetTimer(() => SystemCursor(true), -600)

        ; Block standard input
        try BlockInput("On")
    } else {
        Toggle := 0
        ; --- RESTORE NORMAL SYSTEM STATE ---
        try BlockInput("Off")
        SystemCursor(false)
        try WinShow("ahk_class Shell_TrayWnd")

        ; Safely close ONLY the fake update screen
        CloseFakeScreen()
    }
}

; Register User Configured Hotkey
DefaultHotkey := "^!u"
ActiveHotkey := ReadConfigVal("hotkey", DefaultHotkey)

try {
    Hotkey(ActiveHotkey, ToggleFakeScreen, "On")
} catch {
    ActiveHotkey := DefaultHotkey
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
        "Space","Enter","Tab","Esc","BS","Del","Ins","Home","End","PgUp","PgDn",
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
Esc::return
#HotIf

; Check if started in boot mode (only auto-trigger when explicitly launched with --boot)
isBootMode := false
for arg in A_Args {
    if (arg = "--boot" || arg = "/boot") {
        isBootMode := true
        break
    }
}

; If starting as soon as system boots, trigger fake update screen after short desktop init delay
if (isBootMode) {
    SetTimer(() => ToggleFakeScreen(), -1500)
}
