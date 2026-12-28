@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion

REM ============================================================
REM  Map compiler (Windows + Garry's Mod / Source SDK)
REM  Usage:
REM    compile_map.bat [path_to_garrysmod] [fast] [mapfile.vmf]
REM  Examples:
REM    compile_map.bat
REM    compile_map.bat "D:\Steam\steamapps\common\GarrysMod"
REM    compile_map.bat "D:\Steam\steamapps\common\GarrysMod" fast
REM    compile_map.bat "D:\Steam\steamapps\common\GarrysMod" rp_bangclaw_d.vmf
REM    compile_map.bat "D:\Steam\steamapps\common\GarrysMod" fast rp_bangclaw_d.vmf
REM  Default map: rp_falls.vmf (mapsrc\).
REM ============================================================

set "GMOD=%~1"
if "%GMOD%"=="" set "GMOD=C:\Program Files (x86)\Steam\steamapps\common\GarrysMod"
set "GAME=%GMOD%\garrysmod"
set "BIN=%GMOD%\bin"
set "ROOT=%~dp0.."

set "FAST="
set "VMFFILE=rp_falls.vmf"
if /I "%~2"=="fast" (set "FAST=fast") else (if not "%~2"=="" set "VMFFILE=%~2")
if /I "%~3"=="fast" set "FAST=fast"
if not "%~3"=="" if /I not "%~3"=="fast" set "VMFFILE=%~3"

set "VMF=%ROOT%\mapsrc\%VMFFILE%"
set "MAPNAME=%VMFFILE:.vmf=%"
title Compile %MAPNAME%.bsp

echo.
echo  Garry's Mod : %GMOD%
echo  Game dir    : %GAME%
echo  Map source  : %VMF%
echo  Map name    : %MAPNAME%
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

REM Detail-object rules for rp_falls must sit in the game root before VBSP runs.
if "%MAPNAME%"=="rp_falls" if exist "%ROOT%\mapsrc\frp_detail.vbsp" copy /Y "%ROOT%\mapsrc\frp_detail.vbsp" "%GAME%\frp_detail.vbsp" >nul
REM Custom VRAD falloff: map-specific .rad next to the VMF, or rp_falls' lights_extra.rad.
if exist "%ROOT%\mapsrc\%MAPNAME%.rad" copy /Y "%ROOT%\mapsrc\%MAPNAME%.rad" "%GAME%\maps\%MAPNAME%.rad" >nul
if "%MAPNAME%"=="rp_falls" if exist "%ROOT%\mapsrc\lights_extra.rad" copy /Y "%ROOT%\mapsrc\lights_extra.rad" "%GAME%\maps\rp_falls.rad" >nul

REM --- Remove stale BSPs first -------------------------------------
REM Depending on the build, VBSP writes the fresh BSP either into
REM GAME\maps or next to the VMF (mapsrc\<map>.bsp). If an old .bsp
REM sits in GAME\maps, VVIS/VRAD would happily light the STALE file
REM and your new lighting would never appear in game. Deleting both
REM copies before VBSP makes the freshness check below reliable.
if exist "%GAME%\maps\%MAPNAME%.bsp" del /q "%GAME%\maps\%MAPNAME%.bsp"
if exist "%ROOT%\mapsrc\%MAPNAME%.bsp" del /q "%ROOT%\mapsrc\%MAPNAME%.bsp"

cd /d "%BIN%"

echo === [1/3] VBSP ===
vbsp.exe -both -game "%GAME%" "%VMF%"
if errorlevel 1 goto :fail

REM --- Locate the BSP VBSP really produced and stage it into maps ---
set "FRESH="
if exist "%ROOT%\mapsrc\%MAPNAME%.bsp" set "FRESH=%ROOT%\mapsrc\%MAPNAME%.bsp"
if exist "%GAME%\maps\%MAPNAME%.bsp" set "FRESH=%GAME%\maps\%MAPNAME%.bsp"
if not defined FRESH (
    echo [ERROR] VBSP finished but %MAPNAME%.bsp was not found in either:
    echo   %ROOT%\mapsrc\%MAPNAME%.bsp
    echo   %GAME%\maps\%MAPNAME%.bsp
    goto :fail
)
copy /Y "%FRESH%" "%GAME%\maps\%MAPNAME%.bsp" >nul
echo Fresh BSP from VBSP: %FRESH%
for %%F in ("%GAME%\maps\%MAPNAME%.bsp") do echo BSP size: %%~zF bytes

echo.
echo === [2/3] VVIS %FAST% ===
if /I "%FAST%"=="fast" (
    vvis.exe -fast -game "%GAME%" "%MAPNAME%"
) else (
    vvis.exe -game "%GAME%" "%MAPNAME%"
)
if errorlevel 1 goto :fail

echo.
echo === [3/3] VRAD -final ===
vrad.exe -both -final -game "%GAME%" "%MAPNAME%"
if errorlevel 1 goto :fail

echo.
echo [OK] Compiled: %GAME%\maps\%MAPNAME%.bsp
if not exist "%ROOT%\map\out" mkdir "%ROOT%\map\out"
copy /Y "%GAME%\maps\%MAPNAME%.bsp" "%ROOT%\map\out\%MAPNAME%.bsp" >nul
echo      Copy    : %ROOT%\map\out\%MAPNAME%.bsp
echo.
echo  Check the VBSP log above for "Leak" — if present, open the .lin pointfile in Hammer.
echo  If VRAD printed WARNING lines (light_spot, leaked, missing material),
echo  scroll up / re-run and copy the last ~30 lines — they say what is wrong.
echo  Restart Garry's Mod / changelevel %MAPNAME% to test.
pause
exit /b 0

:fail
echo.
echo [ERROR] Compilation failed at one of the stages above. Read the log output.
pause
exit /b 1
