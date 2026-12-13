@echo off
chcp 65001 >nul
setlocal EnableExtensions
rem ---- pac2vni launcher: finds a usable Python (3.8+) on this PC ----
set "SCRIPT=%~dp0pac2vni.py"
set "PYCMD="

call :try_py "py -3"
if not defined PYCMD call :try_py "python"
if not defined PYCMD call :try_py "python3"

if defined PYCMD goto :run

echo.
echo  [ES] No se encontró Python 3.8 o posterior en este PC.
echo  [EN] No Python 3.8+ found on this PC.
echo.
echo  [ES] ¿Qué deseas hacer?
echo       1) Instalar Python automáticamente (última versión oficial,
echo          sin necesidad de administrador)
echo       2) Abrir la página de descarga e instalar a mano
echo       3) Salir
echo  [EN] What do you want to do?
echo       1) Install Python automatically (latest official version,
echo          no admin required)
echo       2) Open the download page and install manually
echo       3) Exit
echo.
set "OPCION="
set /p "OPCION=  [ES] Elige 1, 2 o 3:  [EN] Choose 1, 2 or 3: "

if "%OPCION%"=="1" goto :install_auto
if "%OPCION%"=="2" goto :open_page
goto :bye

rem ---- Option 1: download the latest official installer from python.org.
rem  Truly version-agnostic: it reads the FTP listing at python.org, walks
rem  the versions from newest to oldest and installs the first one that
rem  actually has a Windows installer (alpha folders have none). Runs the
rem  official silent installer per-user (no admin needed). No winget.
:install_auto
echo.
echo  [ES] Descargando la última versión estable de Python desde python.org...
echo        (puede tardar unos minutos)
echo  [EN] Downloading the latest stable Python from python.org...
echo        (may take a few minutes)
echo.
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ProgressPreference='SilentlyContinue';[Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12;$h=(Invoke-WebRequest 'https://www.python.org/ftp/python/' -UseBasicParsing).Content;$m=[regex]::Matches($h,'href=.(\d+)\.(\d+)\.(\d+)/');if(-not $m -or $m.Count -eq 0){exit 1};$vs=$m|ForEach-Object{[version]($_.Groups[1].Value+'.'+$_.Groups[2].Value+'.'+$_.Groups[3].Value)}|Sort-Object -Descending;$f=$env:TEMP+'\python-latest-installer.exe';$ok=$false;foreach($cand in $vs){$u='https://www.python.org/ftp/python/'+$cand+'/python-'+$cand+'-amd64.exe';try{Invoke-WebRequest $u -OutFile $f -UseBasicParsing -ErrorAction Stop;$ok=$true;Write-Host ('  Python '+$cand);break}catch{}};if(-not $ok){exit 2};$p=Start-Process $f -ArgumentList '/quiet','InstallAllUsers=0','PrependPath=1','Include_launcher=1','Include_test=0' -Wait -PassThru;exit $p.ExitCode"
set "PS_ERR=%errorlevel%"
if "%PS_ERR%"=="0" goto :find_python
if "%PS_ERR%"=="3010" goto :find_python
goto :auto_fail

rem ---- Locate the freshly installed python.exe and run the script with it ----
:find_python
echo.
echo  [ES] Instalación completada. Buscando Python instalado...
echo  [EN] Installation finished. Looking for the installed Python...
set "DIRECT_PY="
for /d %%D in ("%LocalAppData%\Programs\Python\Python3*") do if exist "%%~fD\python.exe" set "DIRECT_PY=%%~fD\python.exe"
if not defined DIRECT_PY for /d %%D in ("C:\Program Files\Python3*") do if exist "%%~fD\python.exe" set "DIRECT_PY=%%~fD\python.exe"
if not defined DIRECT_PY goto :py_not_found
"%DIRECT_PY%" -c "import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)" >nul 2>nul
if not errorlevel 1 goto :run_direct

:py_not_found
echo.
echo  [ES] Python se instaló, pero esta consola aún no lo encuentra.
echo       Cierra esta ventana, abre una nueva y ejecuta pac2vni.bat de nuevo.
echo  [EN] Python was installed, but this console cannot find it yet.
echo       Close this window, open a new one and run pac2vni.bat again.
echo.
pause
exit /b 0

:run_direct
echo.
echo  [ES] Python encontrado. Continuando...
echo  [EN] Python found. Continuing...
"%DIRECT_PY%" "%SCRIPT%" %*
exit /b %errorlevel%

:auto_fail
echo.
if not "%PS_ERR%"=="1" goto :af2
echo  [ES] No pude obtener la lista de versiones desde python.org.
echo  [EN] Could not fetch the version list from python.org.
goto :af3
:af2
echo  [ES] La descarga o instalación automática falló (código %PS_ERR%).
echo  [EN] The automatic download or installation failed (code %PS_ERR%).
:af3
echo  [ES] Abro la página de descarga en el navegador para instalar a mano.
echo  [EN] Opening the download page in your browser to install manually.
echo.
start "" "https://www.python.org/downloads/"
echo  [ES] Instala Python y marca la casilla "Add python.exe to PATH".
echo       Después, abre una consola nueva y ejecuta pac2vni.bat de nuevo.
echo  [EN] Install Python and tick "Add python.exe to PATH".
echo       Then open a new console and run pac2vni.bat again.
echo.
pause
exit /b 1

:open_page
start "" "https://www.python.org/downloads/"
echo  [ES] Abierta la página de descarga en el navegador.
echo       Instala Python y marca la casilla "Add python.exe to PATH".
echo       Después, abre una consola nueva y ejecuta pac2vni.bat de nuevo.
echo  [EN] Download page opened in your browser.
echo       Install Python and tick "Add python.exe to PATH".
echo       Then open a new console and run pac2vni.bat again.
echo.
pause
exit /b 0

:bye
echo.
echo  [ES] Operación cancelada. Para instalar Python manualmente:
echo       https://www.python.org/downloads/
echo       (marca la casilla "Add python.exe to PATH" durante la instalación)
echo  [EN] Cancelled. To install Python manually:
echo       https://www.python.org/downloads/
echo       (tick "Add python.exe to PATH" during setup)
echo.
pause
exit /b 1

:run
%PYCMD% "%SCRIPT%" %*
exit /b %errorlevel%

rem ---- helper: keep $1 only if it is a real Python >= 3.8 ----
rem (the Microsoft Store "python" stub fails this test, so it is skipped)
:try_py
%~1 -c "import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)" >nul 2>nul
if not errorlevel 1 set "PYCMD=%~1"
exit /b 0