@echo off
cd /d "%~dp0"

:: 1. Force use of Python 3.12 for libraries
py -3.12 -m pip install pandas supabase pywin32 openpyxl lipana streamlit-autorefresh --quiet

:: 2. Launch the app using the 'py' launcher 
:: We use 'start' so the batch file can close itself immediately
start "" pyw -3.12 app.py
exit