@echo off
cd /d "%~dp0flask-app"
echo.
echo Running full system validation...
echo Ensure backend is running first (run_backend.bat)
echo.
python run_demo_validation.py
pause
