@echo off
REM MOSI ASSIST 4.0.1 PUBLIC RED GENESIS - portable launcher
setlocal
cd /d "%~dp0"
if exist "k47sum070.exe" (
    "k47sum070.exe" %*
) else (
    echo k47sum070.exe not found. Please run from the extracted package directory.
    exit /b 1
)
exit /b %errorlevel%
