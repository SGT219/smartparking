@echo off
title SmartPark 启动中...

echo [1/2] 启动后端 (Flask :5000)...
cd /d "%~dp0parking_system"
start "SmartPark-Backend" cmd /k "..\venv\Scripts\python.exe -u app.py"
timeout /t 5 /nobreak >nul

echo [2/2] 启动前端 (Vite :3000)...
cd /d "%~dp0frontend"
start "SmartPark-Frontend" cmd /k "npx vite --port 3000 --host 0.0.0.0"

echo.
echo ==========================================
echo   SmartPark 启动完成！
echo   后端: http://localhost:5000
echo   前端: http://localhost:3000
echo ==========================================
pause
