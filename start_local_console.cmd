@echo off
setlocal
cd /d "%~dp0"

set "URL=http://127.0.0.1:8765"
set "OPEN_URL=%URL%/?v=%RANDOM%%RANDOM%"
set "PYTHON_CMD=python"

powershell -NoProfile -ExecutionPolicy Bypass -Command "try { $r = Invoke-RestMethod -Uri '%URL%/api/health' -TimeoutSec 2; if ($r.status -eq 'ok' -and $r.api_auth -eq 'runtime_token' -and $r.app -eq 'ai_music_workflow_console') { exit 0 }; exit 1 } catch { exit 1 }" >nul 2>nul
if "%ERRORLEVEL%"=="0" (
  start "" "%OPEN_URL%"
  exit /b 0
)

where %PYTHON_CMD% >nul 2>nul
if not "%ERRORLEVEL%"=="0" (
  set "PYTHON_CMD=py"
  where %PYTHON_CMD% >nul 2>nul
)

if not "%ERRORLEVEL%"=="0" (
  echo Python was not found on PATH.
  echo Install Python 3.10+ or run manually:
  echo python -m ai_music_workflow serve-app --host 127.0.0.1 --port 8765
  pause
  exit /b 1
)

echo Starting AI Music Workflow local console...
echo %URL%
%PYTHON_CMD% -m ai_music_workflow serve-app --host 127.0.0.1 --port 8765
pause
