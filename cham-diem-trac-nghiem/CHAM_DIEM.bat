@echo off
chcp 65001 >nul
title Cham diem ca thu muc
cd /d "%~dp0"
python app\cham.py
echo.
if exist "ket_qua\bang_diem.xlsx" start "" "ket_qua"
pause
