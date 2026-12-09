@echo off
setlocal
python -B "%~dp0run_demo_v2.py" %*
exit /b %errorlevel%
