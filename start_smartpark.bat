@echo off
cd /d g:\停车场系统作业\parking_system
start "SmartPark Backend" ..\venv\Scripts\python.exe -u app.py
timeout /t 3 /nobreak >nul
cd /d g:\停车场系统作业\frontend
start "SmartPark Frontend" npx vite --port 3000 --host 0.0.0.0
echo SmartPark started.
echo Backend: http://localhost:5000
echo Frontend: http://localhost:3000
pause
