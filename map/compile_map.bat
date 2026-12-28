@echo off
chcp 65001 >nul
title RP Falls — compile rp_falls.bsp
setlocal EnableDelayedExpansion

REM ============================================================
REM  RP FALLS map compiler (Windows + Garry's Mod / Source SDK)
REM  Usage:
REM    compile_map.bat [path_to_garrysmod] [fast]
REM  Examples:
REM    compile_map.bat
REM    compile_map.bat "D:\Steam\steamapps\common\GarrysMod"
REM    compile_map.bat "D:\Steam\steamapps\common\GarrysMod" fast
REM ============================================================

set "GMOD=%~1"
if "%GMOD%"=="" set "GMOD=C:\Program Files (x86)\Steam\steamapps\common\GarrysMod"
set "GAME=%GMOD%\garrysmod"
set "BIN=%GMOD%\bin"
set "ROOT=%~dp0.."
set "VMF=%ROOT%\mapsrc\rp_falls.vmf"
set "FAST=%~2"

echo.
echo  Garry's Mod : %GMOD%
echo  Game dir    : %GAME%
echo  Map source  : %VMF%
echo.

for %%F in (vbsp.exe vvis.exe vrad.exe) do (
    if not exist "%BIN%\%%F" (
        echo [ERROR] Not found: %BIN%\%%F
        echo Install Garry's Mod (or Source SDK Base 2013 / Hammer++) and pass its path.
        pause
        exit /b 1
    )
)
if not exist "%VMF%" (
    echo [ERROR] VMF not found: %VMF%
    pause
    exit /b 1
)

REM Detail-object rules must sit in the game root before VBSP runs.
if exist "%ROOT%\mapsrc\frp_detail.vbsp" copy /Y "%ROOT%\mapsrc\frp_detail.vbsp" "%GAME%\frp_detail.vbsp" >nul
REM Custom light falloff for VRAD (auto-loaded as <mapname>.rad next to compile).
if exist "%ROOT%\mapsrc\lights_extra.rad" copy /Y "%ROOT%\mapsrc\lights_extra.rad" "%GAME%\maps\rp_falls.rad" >nul

cd /d "%BIN%"

echo === [1/3] VBSP ===
vbsp.exe -both -game "%GAME%" "%VMF%"
if errorlevel 1 goto :fail

echo.
echo === [2/3] VVIS %FAST% ===
if /I "%FAST%"=="fast" (
    vvis.exe -fast -game "%GAME%" rp_falls
) else (
    vvis.exe -game "%GAME%" rp_falls
)
if errorlevel 1 goto :fail

echo.
echo === [3/3] VRAD -final ===
vrad.exe -both -final -game "%GAME%" rp_falls
if errorlevel 1 goto :fail

echo.
echo [OK] Compiled: %GAME%\maps\rp_falls.bsp
if not exist "%ROOT%\map\out" mkdir "%ROOT%\map\out"
copy /Y "%GAME%\maps\rp_falls.bsp" "%ROOT%\map\out\rp_falls.bsp" >nul
echo      Copy    : %ROOT%\map\out\rp_falls.bsp
echo.
echo  Check the VBSP log above for "Leak" — if present, open the .lin pointfile in Hammer.
echo  Restart Garry's Mod / changelevel rp_falls to test.
pause
exit /b 0

:fail
echo.
echo [ERROR] Compilation failed at one of the stages above. Read the log output.
pause
exit /b 1
