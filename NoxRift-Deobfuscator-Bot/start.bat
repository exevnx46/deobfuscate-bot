@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  echo Python Launcher was not found. Install Python 3.11+ and enable PATH.
  pause
  exit /b 1
)
if not exist .venv\Scripts\python.exe py -3 -m venv .venv
if errorlevel 1 goto :error
.venv\Scripts\python.exe -m pip install --upgrade pip
if errorlevel 1 goto :error
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto :error
if not exist .env (
  copy .env.example .env >nul
  echo Created .env. Add your Discord token to DISCORD_TOKEN, then run start.bat again.
  notepad .env
  pause
  exit /b 1
)
.venv\Scripts\python.exe bot.py
if errorlevel 1 goto :error
exit /b 0
:error
echo Startup failed. Read the error above.
pause
exit /b 1
