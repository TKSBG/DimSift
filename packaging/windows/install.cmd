@echo off
setlocal DisableDelayedExpansion
set "PYLAUNCHER_ALLOW_INSTALL="
set "PYTHON_MANAGER_AUTOMATIC_INSTALL=false"
set "status=2"
if not "%~2"=="" goto usage
if not "%~1"=="" if /i not "%~1"=="--quiet" goto usage
if defined DIMSIFT_PYTHON goto custom
python -I -B -c "import sys;sys.exit(sys.version_info[:2] != (3,12) or sys.maxsize < 2**32)" >nul 2>&1
if not errorlevel 1 goto python
py -3.12 -I -B -c "import sys;sys.exit(sys.maxsize < 2**32)" >nul 2>&1
if not errorlevel 1 goto launcher
echo Install CPython 3.12 x64 or set DIMSIFT_PYTHON to its python.exe path.
goto finish
:custom
"%DIMSIFT_PYTHON%" -I -B -X utf8 "%~dp0bootstrap.py"
goto result
:python
python -I -B -X utf8 "%~dp0bootstrap.py"
goto result
:launcher
py -3.12 -I -B -X utf8 "%~dp0bootstrap.py"
goto result
:result
if errorlevel 1 goto failed
set "status=0"
echo Ready. Drop one PDF on review.cmd or double-click it for the sample.
goto finish
:failed
echo Setup failed. Check the Python version and the extraction directory.
goto finish
:usage
echo Usage: install.cmd [--quiet]
:finish
if /i not "%~1"=="--quiet" pause
exit /b %status%
