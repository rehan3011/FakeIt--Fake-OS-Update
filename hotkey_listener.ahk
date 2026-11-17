#Requires AutoHotkey v2.0
#SingleInstance Force

ConfigFile := A_ScriptDir . "\config.json"
PidFile := A_ScriptDir . "\ahk_listener.pid"

currentPid := DllCall("GetCurrentProcessId", "UInt")
try FileAppend(String(currentPid), PidFile, "UTF-8")

OnExit(CleanExit)
CleanExit(ExitReason, ExitCode) {
    global PidFile
    try {
        if FileExist(PidFile)
            FileDelete(PidFile)
    }
}
FindBrowser() {
    localAppData := EnvGet("LOCALAPPDATA")
    paths := [
        "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        "C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        localAppData . "\Microsoft\Edge\Application\msedge.exe",
        "C:\Program Files\Google\Chrome\Application\chrome.exe"
    ]
    for p in paths {
        if (p != "" && FileExist(p))
            return p
    }
    return ""
}

LaunchFakeScreen() {
    browser := FindBrowser()
    htmlPath := A_ScriptDir . "\screens\index.html"
    fileUrl := "file:///" . StrReplace(htmlPath, "\", "/")
    if (browser != "") {
        cmd := '"' . browser . '" --app="' . fileUrl . '" --kiosk --edge-kiosk-type=fullscreen --no-first-run --disable-pinch'
        Run(cmd)
    } else {
        Run(fileUrl)
    }
}

Tray := A_TrayMenu
Tray.Delete()
Tray.Add("Toggle Fake Screen", (*) => LaunchFakeScreen())
Tray.Add("Exit", (*) => ExitApp())

Global Toggle := 0
ToggleFakeScreen(*) {
    global Toggle
    Toggle := !Toggle
    SetTitleMatchMode(2)
    if (Toggle) {
        LaunchFakeScreen()
    } else {
        if WinExist("Fake Windows Update")
            WinClose("Fake Windows Update")
    }
}
Hotkey("^!u", ToggleFakeScreen, "On")

