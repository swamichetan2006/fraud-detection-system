@echo off
cd /d "%~dp0flask-app"
echo.
echo ============================================================
echo Backend running at: http://localhost:5000
echo ============================================================
echo.
python serve_model.py
