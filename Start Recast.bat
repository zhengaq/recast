@echo off
rem Starts Recast with no console window. If it is already running, opens it.
rem If this PC has no Python yet, offers to install it first.
setlocal
cd /d "%~dp0"

call :findpython
if /i "%~1"=="--quit" goto :ask
if /i "%~1"=="--status" goto :ask
if defined PY goto :found

echo Recast needs Python, and this PC does not have it yet.
call winget --version >nul 2>nul
if errorlevel 1 goto :manual
echo.
echo It can be installed now from python.org through winget, the installer
echo that comes with Windows. About 30 MB, for your Windows account only,
echo no administrator rights needed.
echo.
set "ANSWER=Y"
set /p "ANSWER=Install Python now? [Y/n] "
if /i not "%ANSWER:~0,1%"=="Y" goto :manual
echo.
call winget install --id Python.Python.3.13 -e --scope user --accept-package-agreements --accept-source-agreements
call :findpython
if defined PY goto :found
rem Some winget versions refuse the per-user choice: let the installer pick.
call winget install --id Python.Python.3.13 -e --accept-package-agreements --accept-source-agreements
call :findpython
if defined PY goto :found
echo.
echo Python is still not visible to this window. If the install above reported
echo success, close this window and start this file again.
echo.
pause
exit /b 1

:found
rem The Anthropic SDK is only needed when Settings is set to use an API key.
call %PY% "%~dp0recast.py" --needs-sdk >nul 2>nul
if errorlevel 1 goto :install
goto :start

:install
echo Installing the Anthropic SDK for the API key option. This takes a minute.
call %PY% -m pip install --upgrade anthropic
if errorlevel 1 goto :installfailed

:start
call %PY% "%~dp0recast.py" --launch
exit /b 0

rem ---- Stop Recast.bat comes here: ask the running copy, start nothing. ----
:ask
if not defined PY goto :nopython
call %PY% "%~dp0recast.py" %1
exit /b 0

:nopython
echo Recast is not running: this PC has no Python.
exit /b 0

:manual
echo.
echo To install Python yourself, run this in a terminal, or download it from
echo https://www.python.org/downloads/ and then start this file again:
echo.
echo     winget install Python.Python.3.13
echo.
pause
exit /b 1

:installfailed
echo.
echo The install failed. Check your internet connection and run this file again.
pause
exit /b 1

rem ---- Sets PY to a Python 3.10+ that has tkinter, or leaves it empty. ----
rem A fresh install is not on PATH for a window that was already open, so
rem the usual install folders are checked as well. "call" keeps this script
rem going when py or python is itself a script, as with pyenv.
:findpython
set "PY="
call py -3 -c "import tkinter,sys;sys.exit(sys.version_info[1] in range(10))" >nul 2>nul
if not errorlevel 1 set "PY=py -3"
if defined PY exit /b 0
call python -c "import tkinter,sys;sys.exit(sys.version_info[1] in range(10))" >nul 2>nul
if not errorlevel 1 set "PY=python"
if defined PY exit /b 0
call :scan "%LOCALAPPDATA%\Programs\Python" "Python3*"
call :scan "%LOCALAPPDATA%\Python" "pythoncore-3*"
call :scan "%ProgramFiles%" "Python3*"
exit /b 0

:scan
if defined PY exit /b 0
if not exist "%~1" exit /b 0
for /f "delims=" %%D in ('dir /b /ad "%~1\%~2" 2^>nul') do call :trypython "%~1\%%D\python.exe"
exit /b 0

:trypython
if defined PY exit /b 0
if not exist "%~1" exit /b 0
"%~1" -c "import tkinter,sys;sys.exit(sys.version_info[1] in range(10))" >nul 2>nul
if not errorlevel 1 set PY="%~1"
exit /b 0
