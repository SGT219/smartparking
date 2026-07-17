@echo off
title SmartPark 一键安装

echo ============================================
echo   SmartPark 智能停车场管理系统 - 环境安装
echo ============================================
echo.

:: 检查 Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 未检测到 Python，请先安装 Python 3.10+
    echo 下载地址: https://www.python.org/downloads/
    pause
    exit /b 1
)
echo [检测] Python 已安装

:: 检查 Node.js
node --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 未检测到 Node.js，请先安装 Node.js
    echo 下载地址: https://nodejs.org/
    pause
    exit /b 1
)
echo [检测] Node.js 已安装

:: 创建虚拟环境
echo.
echo [1/3] 创建 Python 虚拟环境...
if not exist "venv\Scripts\python.exe" (
    python -m venv venv
    echo [完成] 虚拟环境创建成功
) else (
    echo [跳过] 虚拟环境已存在
)

:: 安装 Python 依赖
echo.
echo [2/3] 安装 Python 依赖 (可能需要几分钟)...
venv\Scripts\pip.exe install --upgrade pip -q
venv\Scripts\pip.exe install -r parking_system\requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
if %errorlevel% neq 0 (
    echo [重试] 清华源失败，改用官方源...
    venv\Scripts\pip.exe install -r parking_system\requirements.txt
)
echo [完成] Python 依赖安装完成

:: 安装前端依赖
echo.
echo [3/3] 安装前端依赖...
cd /d "%~dp0frontend"
call npm install
cd /d "%~dp0"
echo [完成] 前端依赖安装完成

:: 配置 .env
echo.
if not exist "parking_system\.env" (
    echo [提示] 正在创建默认配置文件 .env ...
    copy "parking_system\.env.example" "parking_system\.env" >nul
    echo [提示] 请编辑 parking_system\.env 填写数据库密码等信息
) else (
    echo [跳过] .env 配置文件已存在
)

echo.
echo ============================================
echo   安装完成！
echo.
echo   启动方式: 双击 start_smartpark.bat
echo   或手动:
echo     cd parking_system
echo     ..\venv\Scripts\python.exe app.py
echo.
echo   前端: http://localhost:3000
echo   后端: http://localhost:5000
echo ============================================
pause
