@echo off
cd /d "%~dp0"
echo === STEP 1: what is downloaded, which URL to open next ===
echo.
python check_downloads.py --next 3 %*
echo.
pause
