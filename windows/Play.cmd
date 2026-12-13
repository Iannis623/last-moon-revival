@echo off
cd /d "%~dp0"
set "QT_QPA_PLATFORM=windows"
set "QT_PLUGIN_PATH=%~dp0runtime\PySide6\plugins"
set "QT_ENABLE_HIGHDPI_SCALING=0"
set "QT_SCALE_FACTOR=1"
"%~dp0runtime\python.exe" -B "%~dp0online\play.py"
if errorlevel 1 pause
