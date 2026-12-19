@echo off
cd /d "%~dp0"
chcp 65001 >nul
python -B -X utf8 app\mobile.py
pause
