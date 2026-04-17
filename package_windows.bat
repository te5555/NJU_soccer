@echo off
setlocal
cd /d "%~dp0"

where py >nul 2>nul
if errorlevel 1 (
  echo Python launcher ^(py^) not found. Please install Python 3 for Windows first.
  exit /b 1
)

py -3 -m pip install -r requirements-build.txt
if errorlevel 1 exit /b 1

py -3 scripts\build_release.py windows
if errorlevel 1 exit /b 1

echo.
echo Windows package created in release\windows
