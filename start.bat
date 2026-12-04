@echo off
cd /d "%~dp0"
start "OrthoMap" wt.exe -d "%cd%" cmd /k "set PYTHONDONTWRITEBYTECODE=1&& python -B -m engine"
