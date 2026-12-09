@echo off
REM MOSI ASSIST 4.0 PUBLIC DEMO - Windows CMD Launcher (run-windows.bat)
setlocal
cd /d "%~dp0"
if exist "dist\k47sum070.exe" (
    start "" "dist\k47sum070.exe" %*
) else if exist "k47sum070.exe" (
    start "" "k47sum070.exe" %*
) else (
    echo k47sum070.exe not found. Please run from the extracted package directory.
    pause
    exit /b 1
)