@echo off
setlocal
set "PYTHONUTF8=1"
if not defined ZG_PYTHON if defined VIRTUAL_ENV set "ZG_PYTHON=%VIRTUAL_ENV%\Scripts\python.exe"
if not defined ZG_PYTHON if exist "%~dp0..\zg620\Scripts\python.exe" set "ZG_PYTHON=%~dp0..\zg620\Scripts\python.exe"
if not defined ZG_PYTHON set "ZG_PYTHON=python"
"%ZG_PYTHON%" -B -u "%~dp0run.py" %*
set "STATUS=%ERRORLEVEL%"
if not "%STATUS%"=="0" (
    echo Check your Python environment and Isaac Sim version. See README.md.
    if not defined ZG_NO_PAUSE pause
)
endlocal & exit /b %STATUS%
