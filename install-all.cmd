@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\install.ps1"
set "result=%errorlevel%"
echo.
if "%result%"=="0" (echo Installation completed.) else (echo Installation failed. See the log path above.)
pause
exit /b %result%
