@echo off
echo [Cyphron] Parando instancias anteriores...
taskkill /F /IM python.exe >nul 2>&1
timeout /t 2 /nobreak >nul
echo [Cyphron] Iniciando backend na porta 8080...
cd /d "%~dp0"
python -m uvicorn app.main:app --host 0.0.0.0 --port 8080 --reload
pause
