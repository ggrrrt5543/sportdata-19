@echo off
cd /d "%~dp0"
echo === STEP 3: db.csv + sofa.csv -^> three files + Excel ===
echo.
python join_db.py --db db.csv --sofa out\sofa.csv %*
echo.
pause
