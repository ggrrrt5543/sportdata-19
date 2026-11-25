@echo off
cd /d "%~dp0"
echo === STEP 2: build sofa.csv from downloaded JSON ===
echo.
python build_sofa.py %*
echo.
pause
