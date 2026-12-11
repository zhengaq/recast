@echo off
rem Stops Recast, even if it has stopped answering.
call "%~dp0Start Recast.bat" --quit
echo.
pause
