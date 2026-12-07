@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

REM ============================================================================
REM One-Click Runner for Dual-Charge-Layer InGaAs/InAlAs APD Simulations
REM Runs 01..08 in Silvaco ATLAS, then (if Python exists) analyzes & builds PPT.
REM ============================================================================

REM Optional: set SILVACO_ROOT manually if Silvaco is in a custom location
set "SILVACO_ROOT="
set "ATLAS_EXE="

for %%D in ("D:\sedatools" "C:\sedatools" "D:\Program Files\sedatools" "C:\Program Files\sedatools" "D:\Silvaco" "C:\Silvaco") do (
    if exist "%%~D\exe\atlas.exe" (
        set "SILVACO_ROOT=%%~D"
        set "ATLAS_EXE=%%~D\exe\atlas.exe"
        goto :found_atlas
    )
)

where atlas.exe >nul 2>&1
if %errorlevel%==0 (
    set "ATLAS_EXE=atlas.exe"
    goto :found_atlas
)

echo [ERROR] Could not find Silvaco atlas.exe!
echo Please edit SILVACO_ROOT in run_all.bat or open 01..08 in DeckBuild GUI.
pause
exit /b 1

:found_atlas
echo ============================================================================
echo Using ATLAS: %ATLAS_EXE%
echo Working dir: %CD%
echo ============================================================================

set DECKS=01_struct_A.in 02_struct_B.in 03_struct_C.in 04a_A_dark_srh.in 04b_A_dark_tun.in 04c_A_dark_noimp.in 05a_A_photo_noimp.in 05b_A_photo_imp.in 06_A_ac_bandwidth.in 07_A_ac_abrupt_ablation.in 08_A_cv.in

for %%F in (%DECKS%) do (
    echo.
    echo [RUN] %%F  started at %TIME%
    "%ATLAS_EXE%" -attached-process "%%F" > "%%~nF.out" 2>&1
    findstr /C:"Error:" /C:"aborted" "%%~nF.out" >nul 2>&1
    if !errorlevel!==0 (
        echo [WARN] Check %%~nF.out for errors or license warnings!
    ) else (
        echo [OK]   %%F  finished at %TIME%
    )
)

echo.
echo ============================================================================
echo All ATLAS decks finished. Running Python analysis & PPT generator...
echo ============================================================================

set "PY_EXE="
where python >nul 2>&1 && set "PY_EXE=python"
if not defined PY_EXE (
    if exist "%USERPROFILE%\anaconda3\python.exe" set "PY_EXE=%USERPROFILE%\anaconda3\python.exe"
)

if defined PY_EXE (
    "%PY_EXE%" analyze_and_plot.py
    if exist build_ppt.py (
        "%PY_EXE%" build_ppt.py
    )
) else (
    echo [INFO] Python not found in PATH. Run: python analyze_and_plot.py ^&^& python build_ppt.py
)

echo.
echo Done! Check figures\ and ..\双电荷层InGaAs_InAlAs_APD_TCAD仿真报告.pptx
pause
