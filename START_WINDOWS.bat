@echo off
setlocal
cd /d "%~dp0"
title NYC 311 Analytics - Setup and Run

echo =====================================
echo  NYC 311 - Data Analyst Portfolio MVP
echo =====================================
echo.
echo This downloads all NYC 311 requests created during October 1-7, 2025.
echo The live source requires an Internet connection.
echo.

where py >nul 2>nul
if errorlevel 1 (
  echo Python launcher 'py' was not found. Install Python 3.11+.
  goto failed
)

if not exist ".venv\Scripts\python.exe" (
  echo [1/5] Creating virtual environment...
  py -3 -m venv .venv
  if errorlevel 1 goto failed
)

echo [2/5] Installing Python dependencies...
".venv\Scripts\python.exe" -m pip install -e ".[dashboard,dev]"
if errorlevel 1 goto failed

echo [3/5] Downloading official NYC data...
".venv\Scripts\python.exe" -m nyc311 download --start 2025-10-01 --end 2025-10-08
if errorlevel 1 goto failed

echo [4/5] Exporting real data to CSV for Power BI...
".venv\Scripts\python.exe" -m nyc311 export
if errorlevel 1 goto failed

echo [5/5] Opening the local dashboard...
".venv\Scripts\python.exe" -m nyc311 dashboard
exit /b 0

:failed
echo.
echo ERROR: Setup or download did not finish.
echo Review the message above. If download failed, rerun this file.
pause
exit /b 1
