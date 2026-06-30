@echo off
title Daily Bible Reminder - Setup
echo ============================================
echo    Daily Bible Verse Reminder - Setup
echo ============================================
echo.

REM Check Python is installed
py --version >nul 2>&1
IF ERRORLEVEL 1 (
    echo ERROR: Python (py launcher) is not installed or not in PATH.
    echo Please install Python from https://www.python.org/downloads/
    pause
    exit /b 1
)

echo [1/3] Installing required packages...
py -m pip install pystray pillow --quiet
IF ERRORLEVEL 1 (
    echo ERROR: Failed to install packages.
    pause
    exit /b 1
)
echo      Done.
echo.

echo [2/3] Enabling auto-start with Windows...
py "%~dp0bible_reminder.py" --install-autostart
echo.

echo [3/3] Launching app now...
start "" pyw "%~dp0bible_reminder.py"
echo      App started! Look for the cross icon in your system tray.
echo.
echo ============================================
echo  Setup complete! A verse will appear shortly.
echo  Right-click the tray icon to show or quit.
echo ============================================
echo.
pause
