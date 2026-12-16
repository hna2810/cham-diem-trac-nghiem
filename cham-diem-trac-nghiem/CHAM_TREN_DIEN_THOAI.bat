@echo off
chcp 65001 >nul
title Cham diem tren dien thoai - dong cua so nay de tat
cd /d "%~dp0"
python app\web.py
pause
