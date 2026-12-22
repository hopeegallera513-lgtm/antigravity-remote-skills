@echo off
setlocal DisableDelayedExpansion
set "NoDefaultCurrentDirectoryInExePath=1"
rem Launcher: scans all absolute PATH directories for node.exe (rejecting
rem relative/UNC entries, CWD, and node_modules\.bin) before checking standard
rem Windows Node install paths, and delegates directly to scripts\stitch-cli.mjs.

for %%I in ("%~dp0..\..\..") do set "PLUGIN_DIR=%%~fI"
set "LAUNCHER_JS=%PLUGIN_DIR%\scripts\stitch-cli.mjs"

set "NODE_EXE="
set "NODE_BIN_NAME=node.exe"
call :find_node_on_path
set "CAND_NODE=%ProgramFiles%\nodejs\node.exe"
if not defined NODE_EXE call :try_cand_node
set "CAND_NODE=%ProgramFiles(x86)%\nodejs\node.exe"
if not defined NODE_EXE call :try_cand_node
set "CAND_NODE=%LOCALAPPDATA%\Volta\bin\node.exe"
if not defined NODE_EXE call :try_cand_node
set "CAND_NODE=C:\Program Files\nodejs\node.exe"
if not defined NODE_EXE call :try_cand_node

set "STITCH_LAUNCHER_FALLBACK_NODE="
if not defined NODE_EXE (
  set "NODE_BIN_NAME=agy-node.cmd"
  call :find_node_on_path
  if not defined NODE_EXE (
    set "NODE_BIN_NAME=agy-node.exe"
    call :find_node_on_path
  )
  if defined NODE_EXE set "STITCH_LAUNCHER_FALLBACK_NODE=1"
)

if not defined NODE_EXE (
  echo {"success":false,"error":{"code":"FAILED_PRECONDITION","reason":"NODE_NOT_FOUND","message":"Node.js is not installed or not on PATH. The Stitch CLI needs Node.js 22.21+ or 24.5+. Stop and tell the user to install Node.js 22.21+ or 24.5+ from https://nodejs.org or their Node version manager, then try again. Do not install Node.js, edit PATH, or work around this yourself.","requiredNode":"22.21+ or 24.5+"}}
  echo error: Node.js 22.21+ or 24.5+ is required to run the Stitch CLI launcher. 1>&2
  exit /b 127
)

"%NODE_EXE%" --preserve-symlinks --preserve-symlinks-main "%LAUNCHER_JS%" %*
exit /b %ERRORLEVEL%

:find_node_on_path
set "PATH_SCAN="
if defined PATH set "PATH_SCAN=%PATH:"=%"
:scan_path_loop
if not defined PATH_SCAN exit /b 0
set "PATH_CUR=%PATH_SCAN%"
set "PATH_SCAN="
set "PATH_DIR="
for /f "tokens=1* delims=;" %%A in ("%PATH_CUR%") do (
  set "PATH_DIR=%%A"
  set "PATH_SCAN=%%B"
)
if not defined PATH_DIR exit /b 0
rem Require an absolute Windows drive-letter directory (reject relative and UNC paths).
if not "%PATH_DIR:~1,2%"==":\" if not "%PATH_DIR:~1,2%"==":/" goto scan_path_loop
if not "%PATH_DIR:~-1%"=="\" set "PATH_DIR=%PATH_DIR%\"
if not exist "%PATH_DIR%%NODE_BIN_NAME%" goto scan_path_loop
for %%F in ("%PATH_DIR%%NODE_BIN_NAME%") do set "NODE_EXE=%%~fF"
call :check_node_dir
if errorlevel 1 (
  set "NODE_EXE="
  goto scan_path_loop
)
exit /b 0

:try_cand_node
if not defined CAND_NODE exit /b 0
if not exist "%CAND_NODE%" exit /b 0
for %%F in ("%CAND_NODE%") do set "NODE_EXE=%%~fF"
call :check_node_dir
if errorlevel 1 set "NODE_EXE="
exit /b 0

:check_node_dir
rem Rejects NODE_EXE if it lies inside node_modules\.bin or %CD% (unless %CD%
rem is %USERPROFILE% or an ancestor directory so user-scoped installs work).
setlocal DisableDelayedExpansion
for %%A in ("%NODE_EXE%") do set "CUR_DIR=%%~dpA"
if not defined CUR_DIR exit /b 1
if /i not "%CUR_DIR:\node_modules\.bin\=%"=="%CUR_DIR%" exit /b 1
set "CWD_NORM=%CD%"
if not "%CWD_NORM:~-1%"=="\" set "CWD_NORM=%CWD_NORM%\"
if /i "%CUR_DIR%"=="%CWD_NORM%" exit /b 1
set "HOME_DIR=%USERPROFILE%"
if defined HOME_DIR if not "%HOME_DIR:~-1%"=="\" set "HOME_DIR=%HOME_DIR%\"
:walk_home
if not defined HOME_DIR goto walk_node
if /i "%HOME_DIR%"=="%CWD_NORM%" exit /b 0
for %%P in ("%HOME_DIR%..") do set "NEXT_HOME=%%~fP"
if not "%NEXT_HOME:~-1%"=="\" set "NEXT_HOME=%NEXT_HOME%\"
if /i "%NEXT_HOME%"=="%HOME_DIR%" goto walk_node
set "HOME_DIR=%NEXT_HOME%"
goto walk_home
:walk_node
if /i "%CUR_DIR%"=="%CWD_NORM%" exit /b 1
for %%P in ("%CUR_DIR%..") do set "NEXT_DIR=%%~fP"
if not "%NEXT_DIR:~-1%"=="\" set "NEXT_DIR=%NEXT_DIR%\"
if /i "%NEXT_DIR%"=="%CUR_DIR%" exit /b 0
set "CUR_DIR=%NEXT_DIR%"
goto walk_node
