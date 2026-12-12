@echo off
setlocal
title OOBB Shelf Planner
pushd "%~dp0" || exit /b 1
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" working_web.py --open-browser
) else (
    python working_web.py --open-browser
)
set "result=%errorlevel%"
popd
if not "%result%"=="0" (
    echo Shelf planner could not start. Check the message above.
    pause
)
exit /b %result%
