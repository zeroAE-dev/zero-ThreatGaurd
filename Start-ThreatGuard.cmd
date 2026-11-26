@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  where uv >nul 2>&1
  if not errorlevel 1 (
    uv venv .venv || goto failure
  ) else (
    python -m venv .venv || goto failure
  )
)
".venv\Scripts\python.exe" -c "import flask, pypdf, phonenumbers, PIL" >nul 2>&1
if errorlevel 1 (
  where uv >nul 2>&1
  if not errorlevel 1 (
    uv pip install --python ".venv\Scripts\python.exe" -r requirements.txt || goto failure
  ) else (
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto failure
  )
)
".venv\Scripts\python.exe" main.py --open %*
if errorlevel 1 goto failure
exit /b 0
:failure
echo ThreatGuard could not start. Check the message above.
pause
exit /b 1
