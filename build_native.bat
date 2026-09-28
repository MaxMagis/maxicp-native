@echo off
setlocal
cd /d "%~dp0"

echo ============================================================
echo Building MaxiCP Native
echo ============================================================

where java >nul 2>&1
if errorlevel 1 (
    echo ERROR: java was not found on PATH.
    exit /b 1
)

where mvn >nul 2>&1
if errorlevel 1 (
    echo ERROR: Maven was not found on PATH.
    exit /b 1
)

where native-image.cmd >nul 2>&1
if errorlevel 1 (
    echo ERROR: native-image.cmd was not found on PATH.
    exit /b 1
)

echo.
echo [1/4] Building Java project...
call mvn clean package
if errorlevel 1 goto :error

echo.
echo [2/4] Building dependency classpath...
call mvn dependency:build-classpath -Dmdep.outputFile=target\classpath.txt
if errorlevel 1 goto :error

if not exist target\classpath.txt (
    echo ERROR: target\classpath.txt was not created.
    exit /b 1
)

set /p DEPS=<target\classpath.txt

echo.
echo [3/4] Preparing native output directory...
if not exist native mkdir native
del /q native\* 2>nul

echo.
echo [4/4] Building maxicp_native.dll...
call native-image.cmd ^
    --shared ^
    -O3 ^
    -cp "target\classes;%DEPS%" ^
    -o native\maxicp_native

if errorlevel 1 goto :error

if not exist native\maxicp_native.dll (
    echo ERROR: native\maxicp_native.dll was not produced.
    exit /b 1
)

echo.
echo ============================================================
echo MaxiCP Native build successful
echo.
echo DLL:
echo %CD%\native\maxicp_native.dll
echo ============================================================
exit /b 0

:error
echo.
echo ============================================================
echo MaxiCP Native build FAILED
echo ============================================================
exit /b 1