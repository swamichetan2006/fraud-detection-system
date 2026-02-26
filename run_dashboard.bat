@echo off
cd /d "%~dp0dashboard"
echo.
echo ============================================================
echo Dashboard running at: http://localhost:8501
echo ============================================================
echo.
streamlit run streamlit_dashboard.py
