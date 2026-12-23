@echo off
rem Karthmoor: The Last Flame. Double click to play. Nothing to install.
cd /d "%~dp0game"
if not exist "%~dp0windows\python\pythonw.exe" (
  echo The "windows" folder is missing: copy the whole game folder.
  pause
  exit /b 1
)
start "" "%~dp0windows\python\pythonw.exe" "%~dp0game\main.py"
