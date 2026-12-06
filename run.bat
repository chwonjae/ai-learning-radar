@echo off
chcp 65001 >nul
cd /d "%~dp0"

rem Python 찾는 순서
rem 0) uv  1) 지금 활성화된 venv  2) 이 폴더의 .venv  3) RADAR_PYTHON 환경 변수  4) py  5) python
set "PY="
where uv >nul 2>nul && set "PY=uv run --quiet python"
if not defined PY if defined VIRTUAL_ENV if exist "%VIRTUAL_ENV%\Scripts\python.exe" set "PY="%VIRTUAL_ENV%\Scripts\python.exe""
if not defined PY if exist ".venv\Scripts\python.exe" set "PY=".venv\Scripts\python.exe""
if not defined PY if defined RADAR_PYTHON if exist "%RADAR_PYTHON%" set "PY="%RADAR_PYTHON%""
if not defined PY where py >nul 2>nul && py -3 -c "import sys" >nul 2>nul && set "PY=py -3"
if not defined PY python -c "import sys" >nul 2>nul && set "PY=python"
if not defined PY (
  echo [오류] Python을 찾지 못했어요.
  echo 쓰던 venv를 활성화한 터미널에서 run.bat 을 실행하거나, README의 "Python 연결" 부분을 보세요.
  pause
  exit /b 1
)

%PY% -c "import tomllib" >nul 2>nul
if errorlevel 1 (
  echo [오류] Python 버전이 낮아요. 3.11 이상이 필요해요.
  %PY% --version
  pause
  exit /b 1
)

echo 사용하는 Python:
%PY% -c "import sys; print(' ', sys.executable, sys.version.split()[0])"
%PY% ai_radar.py
if exist dashboard.html (
  start "" dashboard.html
) else (
  echo [오류] 대시보드가 만들어지지 않았어요. 위 메시지를 확인하세요.
)
pause
