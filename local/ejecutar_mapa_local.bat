@echo off
setlocal
cd /d "%~dp0\.."
if not "%~1"=="" set SINIESTROS_DATOS=%~1
set STREAMLIT_BROWSER_GATHER_USAGE_STATS=false
uv run --no-project --python 3.12 --with-requirements local\requirements.txt python -m streamlit run local\mapa_exacto.py --server.port 8502
pause
