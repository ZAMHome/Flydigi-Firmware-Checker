@echo off
setlocal
cd /d "%~dp0"
echo Flydigi Firmware Checker - Windows build
echo.
where py >nul 2>nul
if errorlevel 1 (
  echo Python launcher "py" was not found. Install Python 3 from python.org and enable the launcher.
  pause
  exit /b 1
)
py -m pip install --upgrade pip
if errorlevel 1 goto failed
py -m pip install --upgrade pyinstaller
if errorlevel 1 goto failed
py -m PyInstaller --noconfirm --clean --onefile --windowed --name Flydigi_Firmware_Checker Flydigi_Firmware_Checker_curl.py
if errorlevel 1 goto failed
echo.
echo Build complete: dist\Flydigi_Firmware_Checker.exe
pause
exit /b 0
:failed
echo.
echo Build failed. Check the error messages above.
pause
exit /b 1
