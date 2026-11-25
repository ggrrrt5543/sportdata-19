@echo off
cd /d "%~dp0"
echo === STEP 1: what is downloaded (folder: user Downloads) ===
echo.
python check_downloads.py --json-dir "%USERPROFILE%\Downloads" --next 3 %*
echo.
pause
