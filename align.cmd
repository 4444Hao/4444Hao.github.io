@echo off
setlocal
cd /d "%~dp0" || exit /b 1
python -X utf8 scripts\align.py %*
if errorlevel 1 (
    if "%~1"=="" pause
    exit /b 1
)
if not "%~1"=="" exit /b 0
echo Preview: http://127.0.0.1:8000/  ^(Ctrl+C to stop^)
python -X utf8 -m http.server 8000 --bind 127.0.0.1 --directory dist
