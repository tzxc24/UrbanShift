@echo off
setlocal
cd /d "%~dp0"
if not exist tmp mkdir tmp
set "TMP=%CD%\tmp"
set "TEMP=%TMP%"
set "MPLCONFIGDIR=%TMP%"
set "PYTHONUTF8=1"
set "PYTHONNOUSERSITE=1"
set "PYTHONPATH="
set "PYTHONHOME="
set "PYTHONDONTWRITEBYTECODE=1"
set "PYTHON=%CD%\runtime\python.exe"
if not exist "%PYTHON%" set "PYTHON=%CD%\.venv\Scripts\python.exe"
if not exist "%PYTHON%" set "PYTHON=python"
set "OPENBLAS_NUM_THREADS=1"
set "OMP_NUM_THREADS=1"
"%PYTHON%" -u scripts\launch.py %* || goto failed
exit /b 0
:failed
echo UrbanShift failed. See the error above and README.md.
if not defined URBANSHIFT_BATCH pause
exit /b 1
