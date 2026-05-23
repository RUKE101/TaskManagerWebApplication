@echo off
title FishingBot - Self Destroy
echo.
echo 3... 2... 1... УНИЧТОЖЕНИЕ!
echo.

REM Убиваем процессы
taskkill /f /im python.exe /t >nul 2>&1
taskkill /f /im AutoHotkey.exe /t >nul 2>&1
timeout /t 2 /nobreak >nul

REM Удаляем ВСЮ папку
cd /d "%~dp0"
rd /s /q "%~dp0"

REM Самоуничтожение
del /f /q "%~f0"