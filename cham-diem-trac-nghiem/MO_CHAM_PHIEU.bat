@echo off
cd /d "%~dp0"
python -B app\local_app.py
if errorlevel 1 pause
