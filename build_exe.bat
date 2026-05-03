@echo off
REM Build a single-file Windows .exe for tochd-gui.
REM Requires: Python 3.10+ and pip.

setlocal
cd /d "%~dp0"

echo === Installing PyInstaller (if needed) ===
python -m pip install --upgrade pyinstaller || goto :error

echo === Building tochd-gui.exe ===
python -m PyInstaller --noconfirm --onefile --windowed --name tochd-gui tochd_gui.py || goto :error

echo.
echo === Build complete ===
echo Your exe is at: %CD%\dist\tochd-gui.exe
echo.
pause
exit /b 0

:error
echo.
echo *** Build failed ***
pause
exit /b 1
