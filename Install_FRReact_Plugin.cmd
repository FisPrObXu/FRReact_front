@echo off
rem Install the FRReact Native Bridge user plugin into the local Dragonfly profile.
setlocal
set "ROOT=%~dp0"
if exist "%ROOT%_internal\frreact_workbench\__init__.py" (
  powershell -NoProfile -ExecutionPolicy Bypass -File "%ROOT%tools\install_frreact_plugin.ps1" -PackageRoot "%ROOT%." -BridgeRoot "%LOCALAPPDATA%\FRReact\FRReact_front\bridge\dragonfly_bridge" %*
) else (
  powershell -NoProfile -ExecutionPolicy Bypass -File "%ROOT%tools\install_frreact_plugin.ps1" -PackageRoot "%ROOT%." %*
)
set "CODE=%ERRORLEVEL%"
echo.
if not "%CODE%"=="0" (
  echo Plugin installation failed. See the message above.
) else (
  echo Close and restart Dragonfly, then open Utilities - FRReact Native Bridge.
)
if "%~1"=="" pause
exit /b %CODE%
