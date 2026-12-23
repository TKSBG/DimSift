@echo off
setlocal DisableDelayedExpansion
set "status=2"
set "runner=%~dp0.venv\Scripts\python.exe"
set "silent="
if /i "%~1"=="--quiet" set "silent=--quiet"
if defined silent shift /1
if not "%~2"=="" goto usage
if not exist "%runner%" goto missing
if "%~1"=="" goto demo
"%runner%" -I -B -X utf8 "%~dp0review.py" %silent% "%~f1"
goto result
:demo
"%runner%" -I -B -X utf8 "%~dp0review.py" %silent%
goto result
:result
set "status=%errorlevel%"
goto finish
:usage
echo Usage: review.cmd [--quiet] [drawing.pdf]
goto finish
:missing
echo Install DimSift first by running install.cmd.
:finish
if not defined silent pause
exit /b %status%
