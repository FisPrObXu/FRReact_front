@echo off
rem Launch the FRReact Workbench GUI with the project-local runtime.
setlocal
set "ROOT=%~dp0"
set "PYTHON_EXE="
if exist "%ROOT%runtime\python.exe" set "PYTHON_EXE=%ROOT%runtime\python.exe"
if not defined PYTHON_EXE if exist "%ROOT%.venv\Scripts\python.exe" set "PYTHON_EXE=%ROOT%.venv\Scripts\python.exe"
if not defined PYTHON_EXE (
  echo [ERROR] No portable runtime found.
  echo Expected: runtime\python.exe or .venv\Scripts\python.exe
  exit /b 1
)
pushd "%ROOT%"
rem GPU auto-detection is the release default.  Set
rem FRREACT_FRONT_GPU_PREFERRED_NAME explicitly only to pin a specific device.
"%PYTHON_EXE%" -m frreact_workbench %*
set "EXITCODE=%ERRORLEVEL%"
popd
exit /b %EXITCODE%
