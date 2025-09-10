@echo off
chcp 65001 >nul
echo ========================================
echo 自动化小工具快速打包
echo ========================================
echo.

REM 激活conda的py38环境
echo 正在激活conda py38环境...
call conda activate py38
if %errorlevel% neq 0 (
    echo.
    echo ✗ 无法激活py38环境！
    echo.
    echo 可能的原因：
    echo   1. conda未正确初始化
    echo   2. py38环境不存在
    echo.
    echo 请手动执行：
    echo   conda activate py38
    echo   然后重新运行此脚本
    echo.
    pause
    exit /b 1
)

echo ✓ 已激活py38环境
echo.

REM 清理旧的打包文件
echo 清理旧文件...
if exist dist rmdir /s /q dist
if exist build rmdir /s /q build

REM 执行打包命令
echo 开始打包...
pyinstaller -w -n 自动化小工具 ^
  --hidden-import server_runner ^
  --hidden-import log_manager ^
  --hidden-import uvicorn ^
  --hidden-import uvicorn.logging ^
  --hidden-import uvicorn.loops ^
  --hidden-import uvicorn.loops.auto ^
  --hidden-import uvicorn.protocols ^
  --hidden-import uvicorn.protocols.http ^
  --hidden-import uvicorn.protocols.http.auto ^
  --hidden-import uvicorn.protocols.websockets ^
  --hidden-import uvicorn.protocols.websockets.auto ^
  --hidden-import uvicorn.lifespan ^
  --hidden-import uvicorn.lifespan.on ^
  --hidden-import uvicorn.workers ^
  --hidden-import fastapi ^
  --hidden-import starlette ^
  --hidden-import pydantic ^
  --hidden-import clipboard ^
  --hidden-import win32com.shell.shell ^
  --hidden-import asyncio ^
  --hidden-import socket ^
  --hidden-import threading ^
  --collect-all PyQt5 ^
  --collect-all fastapi ^
  --collect-all uvicorn ^
  --collect-all starlette ^
  --collect-data pydantic ^
  automation_service.py

if %errorlevel% eq 0 (
    echo.
    echo ✓ 打包成功！
    echo 可执行文件: dist\自动化小工具\自动化小工具.exe
    
    REM 复制img文件夹到dist
    if exist img (
        echo 复制img文件夹...
        xcopy /E /I /Y img "dist\自动化小工具\img"
    )
) else (
    echo.
    echo ✗ 打包失败！
)

echo.
pause