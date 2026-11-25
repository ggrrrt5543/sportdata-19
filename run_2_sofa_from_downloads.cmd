@echo off
cd /d "%~dp0"
echo === STEP 2: build sofa.csv from JSON in user Downloads ===
echo.
python build_sofa.py --json-dir "%USERPROFILE%\Downloads" --out-dir out %*
echo.
pause
