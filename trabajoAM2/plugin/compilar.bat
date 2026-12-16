@echo off
rem Compila el plugin libGBS.dll y lo copia a plugin\bin\libGBS.dll.
rem Uso: doble clic o "compilar.bat" desde una terminal.
rem Lee la carpeta bin de GMAT y su version de ..\configuracion.json, y usa las
rem cabeceras de plugin\dependencias\GMAT-<version> (dentro de plugin). Todas las rutas son relativas a
rem este fichero: la carpeta del trabajo se puede mover a donde se quiera.
setlocal

rem Las tildes de "Ampliacion de Matematicas" rompen el enlazador de MSVC:
rem se trabaja con la ruta corta de Windows (8.3), que no lleva tildes.
for %%I in ("%~dp0.") do set "PROY=%%~sI"
for %%I in ("%~dp0..") do set "TRABAJO=%%~sI"
set "CONFIG=%TRABAJO%\configuracion.json"
if not exist "%CONFIG%" (
   echo No encuentro configuracion.json en la carpeta del trabajo
   exit /b 1
)

rem gmat_bin y gmat_version de configuracion.json, con lo que cambie
rem configuracion.local.json si existe (Python ya es requisito)
set "GMAT_BIN="
set "GMAT_VER="
for /f "usebackq delims=" %%L in (`python -I -c "import json,os,sys; f=sys.argv[1]; c=json.load(open(f, encoding='utf-8')); l=os.path.join(os.path.dirname(f), 'configuracion.local.json'); c.update(json.load(open(l, encoding='utf-8')) if os.path.exists(l) else {}); print(c['gmat_bin']); print(c['gmat_version'])" "%CONFIG%"`) do (
   if not defined GMAT_BIN (set "GMAT_BIN=%%L") else (set "GMAT_VER=%%L")
)
if not defined GMAT_VER (
   echo No se pudo leer configuracion.json: hacen falta gmat_bin y gmat_version
   exit /b 1
)
if not exist "%GMAT_BIN%\libGmatBase.dll" (
   echo No encuentro GMAT en "%GMAT_BIN%". Pon tu carpeta bin en configuracion.local.json
   exit /b 1
)
if not exist "%PROY%\dependencias\GMAT-%GMAT_VER%\src\base" (
   echo Faltan las cabeceras de GMAT %GMAT_VER% en plugin\dependencias\GMAT-%GMAT_VER%
   exit /b 1
)
for %%I in ("%PROY%\dependencias\GMAT-%GMAT_VER%") do set "GMAT_SRC=%%~sI"
for %%I in ("%PROY%\dependencias\cspice\include") do set "CSPICE_INC=%%~sI"

rem Busca las Build Tools (2022 o 2026) con vswhere, que instala Visual Studio
set "VSWHERE=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe"
set "VSPATH="
for /f "usebackq delims=" %%P in (`"%VSWHERE%" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do set "VSPATH=%%P"
if not defined VSPATH (
   echo No encuentro las Build Tools de Visual Studio con C++. Ver LEEME.md
   exit /b 1
)
call "%VSPATH%\VC\Auxiliary\Build\vcvars64.bat" >nul 2>nul || (echo Fallo al cargar vcvars64.bat & exit /b 1)

rem build\ guarda rutas absolutas: si se creo en otra ruta, se rehace entero
set "BUILD=%PROY%\build"
if exist "%BUILD%\CMakeCache.txt" (
   findstr /x /c:"%PROY%" "%BUILD%\origen.txt" >nul 2>nul || (
      echo build\ se creo en otra ruta: se borra y se vuelve a configurar
      rmdir /s /q "%BUILD%"
   )
)
if not exist "%BUILD%" mkdir "%BUILD%"
> "%BUILD%\origen.txt" echo %PROY%

rem Bibliotecas de importacion de GMAT: se regeneran si cambia la version
set "LIBS=%BUILD%\gmat_libs"
findstr /x /c:"%GMAT_VER%" "%LIBS%\version.txt" >nul 2>nul || (
   echo Generando las bibliotecas de importacion de GMAT %GMAT_VER%...
   python -I "%PROY%\herramientas\generar_libs.py" "%GMAT_BIN%" "%LIBS%" || exit /b 1
)
> "%LIBS%\version.txt" echo %GMAT_VER%

cmake -S "%PROY%" -B "%BUILD%" -G "NMake Makefiles" -DCMAKE_BUILD_TYPE=Release ^
      "-DGMAT_SRC=%GMAT_SRC%" "-DGMAT_LIBS=%LIBS%" "-DCSPICE_INCLUDE=%CSPICE_INC%" || exit /b 1
cmake --build "%BUILD%" || exit /b 1

if not exist "%PROY%\bin" mkdir "%PROY%\bin"
copy /y "%BUILD%\libGBS.dll" "%PROY%\bin\libGBS.dll" >nul || exit /b 1

echo.
echo Listo: plugin\bin\libGBS.dll (GMAT %GMAT_VER%)
