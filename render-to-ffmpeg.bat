@echo off
setlocal
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
  echo ERROR: Python 3.10+ was not found.
  pause
  exit /b 1
)

where ffmpeg >nul 2>nul
if errorlevel 1 (
  echo ERROR: FFmpeg was not found on PATH. Install FFmpeg, then reopen this window.
  pause
  exit /b 1
)

python -m pip install "Pillow>=10,<13"
if errorlevel 1 (
  echo ERROR: Could not install Pillow.
  pause
  exit /b 1
)

python render_to_ffmpeg.py --output output\pro-render-test.mp4 --duration 5 --fps 24 --width 640 --height 360
if errorlevel 1 (
  echo RENDER FAILED.
  pause
  exit /b 1
)

echo.
echo Render completed. Check output\pro-render-test.mp4
pause
