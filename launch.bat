@echo off
title TaskFlow Launcher
cd /d "%~dp0"
start "" "%LOCALAPPDATA%\Python\pythoncore-3.14-64\pythonw.exe" main.py
if %ERRORLEVEL% NEQ 0 (
    python main.py
)
