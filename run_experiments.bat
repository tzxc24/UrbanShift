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
set "URBANSHIFT_OUTPUT="
set "PYTHONHOME="
set "PYTHONDONTWRITEBYTECODE=1"
set "PYTHON=%CD%\runtime\python.exe"
if not exist "%PYTHON%" set "PYTHON=%CD%\.venv\Scripts\python.exe"
if not exist "%PYTHON%" set "PYTHON=python"
set "OPENBLAS_NUM_THREADS=1"
set "OMP_NUM_THREADS=1"
echo [1/5] Verifying local snapshot or downloading missing data
"%PYTHON%" -u scripts\download_data.py || goto failed
"%PYTHON%" -u scripts\download_map.py || goto failed
echo [2/5] Cleaning and projecting records
"%PYTHON%" -u scripts\preprocess.py || goto failed
echo [3/5] Running six experiments
"%PYTHON%" -u scripts\run_experiments.py || goto failed
"%PYTHON%" -u scripts\validate_full.py || goto failed
"%PYTHON%" -u scripts\profile_results.py || goto failed
"%PYTHON%" -u scripts\inspection_list.py || goto failed
"%PYTHON%" -u scripts\evidence.py || goto failed
echo [4/5] Rebuilding scientific figures
"%PYTHON%" -u visualization\figures.py || goto failed
echo [5/5] Verifying data and outputs
"%PYTHON%" -u scripts\verify.py || goto failed
echo Completed. See output\ and data\metadata\.
exit /b 0
:failed
echo UrbanShift failed. See the error above and README.md.
if not defined URBANSHIFT_BATCH pause
exit /b 1


