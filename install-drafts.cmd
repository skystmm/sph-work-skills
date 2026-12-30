@echo off
setlocal DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
set "RESULT=1"
set "CHECKONLY="
for %%A in (%*) do (
  if /i "%%~A"=="--check" set "CHECKONLY=1"
  if /i "%%~A"=="--check-update" set "CHECKONLY=1"
  if /i "%%~A"=="--check-updates" set "CHECKONLY=1"
  if /i "%%~A"=="--help" set "CHECKONLY=1"
  if /i "%%~A"=="-h" set "CHECKONLY=1"
)
set "PYTEST=import sys,venv,ensurepip; sys.exit(sys.version_info < (3,10))"
py -3 -I -B -c "%PYTEST%" >nul 2>&1
if not errorlevel 1 goto launcher
for /f "delims=" %%P in ('where.exe python.exe 2^>nul ^| findstr.exe /i /v "WindowsApps"') do (
  "%%P" -I -B -c "%PYTEST%" >nul 2>&1
  if not errorlevel 1 (
    set "DRAFTPY=%%P"
    goto python
  )
)
set "DRAFTPY=%LocalAppData%\Programs\Python\Python312\python.exe"
if exist "%DRAFTPY%" goto python
if defined CHECKONLY goto missing
where.exe winget.exe >nul 2>&1 || goto missing
winget.exe install --id Python.Python.3.12 --exact --source winget --scope user
if errorlevel 1 goto missing
if not exist "%DRAFTPY%" goto missing
:python
"%DRAFTPY%" -I -B -X utf8 scripts\install_drafts.py %*
set "RESULT=%ERRORLEVEL%"
goto done
:launcher
py -3 -I -B -X utf8 scripts\install_drafts.py %*
set "RESULT=%ERRORLEVEL%"
goto done
:missing
echo Python 3.10+ with pip and venv is needed. Install Python or App Installer ^(winget^) and retry in a new terminal.
:done
popd
if "%~1"=="" pause
exit /b %RESULT%
