@echo off
REM MOSI ASSIST 4.0 PUBLIC DEMO - Windows CMD Launcher (run-windows.bat)
setlocal
cd /d "%~dp0"
if exist "dist\MOSI-DEMO.exe" (
    start "" "dist\MOSI-DEMO.exe" %*
) else if exist "MOSI-DEMO.exe" (
    start "" "MOSI-DEMO.exe" %*
) else (
    echo MOSI-DEMO.exe not found. Please run from the extracted package directory.
    pause
    exit /b 1
)