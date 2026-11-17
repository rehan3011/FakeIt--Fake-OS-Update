@echo off
title Fake Windows Update Control Center
cd /d "%~dp0"

echo ========================================================
echo   Fake Windows Update - Application Launcher
echo ========================================================
echo.

where python >nul 2>nul
if %errorlevel% neq 0 (
    echo [ERROR] Python is not found in your system PATH.
    echo Please install Python 3 or add it to PATH.
    pause
    exit /b 1
)

start "" pythonw.exe app.py
if %errorlevel% neq 0 (
    python.exe app.py
)
exit /b 0
