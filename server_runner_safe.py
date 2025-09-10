"""
安全版本的服务运行器
专门处理打包后的环境问题
"""

import sys
import os
import io

# 首先修复stdout/stderr问题
if sys.stdout is None or not hasattr(sys.stdout, 'isatty'):
    sys.stdout = io.StringIO()
if sys.stderr is None or not hasattr(sys.stderr, 'isatty'):
    sys.stderr = io.StringIO()

# 设置环境变量，禁用彩色输出
os.environ['NO_COLOR'] = '1'
os.environ['TERM'] = 'dumb'

# 现在导入其他模块
import json
import time
import pyautogui
import webbrowser
import win32com.client
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional, Dict, Any
import uvicorn
from datetime import datetime
import clipboard
from log_manager import log_manager
from screen_keeper import screen_keeper, is_locked
import threading
import asyncio
import socket
import traceback
import requests

# FastAPI app
app = FastAPI(
    title="自动化服务API",
    description="基于PyAutoGUI的桌面自动化服务",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# 请求模型
class ExecuteConfigRequest(BaseModel):
    """执行配置请求模型"""
    config_path: str
    return_to_desktop: Optional[bool] = True
    isToken: Optional[bool] = False
    reDataUrl: Optional[str] = None
    reParams: Optional[Dict[str, Any]] = None
    method: Optional[str] = "GET"

def execute_automation_steps(steps, return_to_desktop=True):
    """执行自动化步骤"""
    results = []
    
    if return_to_desktop:
        try:
            shell = win32com.client.Dispatch("Shell.Application")
            shell.MinimizeAll()
            time.sleep(1)
            results.append("已成功切换到桌面")
        except Exception as e:
            try:
                pyautogui.hotkey('win', 'd')
                time.sleep(1.5)
                results.append("已返回桌面（备用方法）")
            except:
                pyautogui.hotkey('win', 'm')
                time.sleep(1.5)
                results.append("已最小化所有窗口")
    
    for step in steps:
        step_type = step.get('type', '')
        action = step.get('action', '')
        
        try:
            if step_type in ['Mouse Click', '鼠标单击']:
                x, y = map(int, action.split(','))
                pyautogui.click(x, y)
                results.append(f"单击 ({x},{y})")
            elif step_type in ['Mouse Double Click', '鼠标双击']:
                x, y = map(int, action.split(','))
                pyautogui.doubleClick(x, y)
                results.append(f"双击 ({x},{y})")
            elif step_type in ['Mouse Right Click', '鼠标右击']:
                x, y = map(int, action.split(','))
                pyautogui.rightClick(x, y)
                results.append(f"右击 ({x},{y})")
            elif step_type in ['Keyboard Input', '键盘输入']:
                pyautogui.write(action)
                results.append(f"输入: {action}")
            elif step_type in ['Keyboard Event', '键盘事件']:
                action_str = action.strip()
                if '+' in action_str:
                    keys = []
                    for k in action_str.split('+'):
                        key = k.strip().lower()
                        if key in ['ctrl', 'control']:
                            key = 'ctrl'
                        elif key in ['win', 'windows', 'super']:
                            key = 'win'
                        elif key == 'alt':
                            key = 'alt'
                        elif key == 'shift':
                            key = 'shift'
                        elif key in ['cmd', 'command']:
                            key = 'cmd'
                        keys.append(key)
                    pyautogui.hotkey(*keys)
                    results.append(f"组合键: {' + '.join(keys)}")
                else:
                    key = action_str.lower()
                    pyautogui.press(key)
                    results.append(f"按键: {key}")
            elif step_type in ['Wait', '等待']:
                time.sleep(float(action))
                results.append(f"等待 {action}秒")
            elif step_type in ['Open Browser', '打开网址']:
                webbrowser.open(action)
                results.append(f"打开: {action}")
            elif step_type in ['Image Click', '图片点击', '图片单击']:
                img_path = os.path.join('img', action)
                if os.path.exists(img_path):
                    location = pyautogui.locateOnScreen(img_path, confidence=0.8)
                    if location:
                        center = pyautogui.center(location)
                        pyautogui.click(center)
                        results.append(f"点击图片: {action}")
                    else:
                        results.append(f"未找到图片: {action}")
            elif step_type in ['Image Double Click', '图片双击']:
                img_path = os.path.join('img', action)
                if os.path.exists(img_path):
                    location = pyautogui.locateOnScreen(img_path, confidence=0.8)
                    if location:
                        center = pyautogui.center(location)
                        pyautogui.doubleClick(center)
                        results.append(f"双击图片: {action}")
                    else:
                        results.append(f"未找到图片: {action}")
                        
            interval = float(step.get('interval', 1))
            time.sleep(interval)
            
        except Exception as e:
            results.append(f"错误: {str(e)}")
            
    return results

@app.get("/")
async def root():
    return {
        "title": "自动化服务API",
        "status": "running",
        "endpoints": [
            "/docs - API文档",
            "/status - 服务状态",
            "/getToken - 执行默认配置",
            "/execute_config - 执行指定配置文件"
        ]
    }

@app.get("/status")
async def get_status():
    current_config_file = "current_automation_config.json"
    default_config_file = "automation_config.json"
    
    using_current = os.path.exists(current_config_file)
    config_file = current_config_file if using_current else default_config_file
    config_loaded = os.path.exists(config_file)
    
    steps_count = 0
    source_file = None
    if config_loaded:
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
                steps_count = len(config.get('steps', []))
                source_file = config.get('source_file', 'unknown')
        except:
            pass
    
    return {
        "status": "online",
        "timestamp": datetime.now().isoformat(),
        "config_loaded": config_loaded,
        "config_file": config_file,
        "using_current_config": using_current,
        "source_file": source_file,
        "steps_count": steps_count
    }

@app.get("/getToken")
async def get_token():
    # 检查是否锁屏
    if is_locked():
        return returnErrorJson("系统已锁屏，无法执行自动化操作", 503)
    
    current_config_file = "current_automation_config.json"
    config_file = current_config_file if os.path.exists(current_config_file) else "automation_config.json"
    
    if not os.path.exists(config_file):
        return returnErrorJson("未找到配置文件", 404)
        
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        steps = config.get('steps', [])
        results = execute_automation_steps(steps, return_to_desktop=True)
        
        log_manager.add_api_call_log(
            endpoint="/getToken",
            config_file=config_file,
            steps_count=len(steps),
            results=results,
            request_data={"return_to_desktop": True}
        )
        
        return returnTokenJson(steps_count=len(steps), details=results)
        
    except Exception as e:
        log_manager.add_log(
            log_type="API_ERROR",
            message=f"API调用失败: /getToken - {str(e)}",
            source="API",
            details={"config_file": config_file, "error": str(e)}
        )
        return returnErrorJson(f"执行失败: {str(e)}")

@app.post("/execute_config")
async def execute_config(request: ExecuteConfigRequest):
    # 检查是否锁屏
    if is_locked():
        return returnErrorJson("系统已锁屏，无法执行自动化操作", 503)
    
    config_path = request.config_path
    
    # 查找配置文件
    if not os.path.isabs(config_path):
        search_paths = [
            config_path,
            os.path.join(os.getcwd(), config_path),
            os.path.join(os.getcwd(), 'configs', config_path),
            os.path.join(os.getcwd(), 'config', config_path)
        ]
        
        config_file = None
        for path in search_paths:
            if os.path.exists(path):
                config_file = path
                break
                
        if not config_file:
            log_manager.add_log(
                log_type="API_ERROR",
                message=f"配置文件未找到: {config_path}",
                source="API",
                details={"config_path": config_path, "endpoint": "/execute_config"}
            )
            return returnErrorJson(f"配置文件未找到: {config_path}", 404)
    else:
        if not os.path.exists(config_path):
            log_manager.add_log(
                log_type="API_ERROR",
                message=f"配置文件不存在: {config_path}",
                source="API",
                details={"config_path": config_path, "endpoint": "/execute_config"}
            )
            return returnErrorJson(f"配置文件不存在: {config_path}", 404)
        config_file = config_path
        
    try:
        # 读取配置文件
        with open(config_file, 'r', encoding='utf-8') as f:
            config = json.load(f)
            
        # 执行自动化步骤
        steps = config.get('steps', [])
        return_desktop = request.return_to_desktop
        results = execute_automation_steps(steps, return_to_desktop=return_desktop)
        
        # 记录日志
        log_manager.add_api_call_log(
            endpoint="/execute_config",
            config_file=config_file,
            steps_count=len(steps),
            results=results,
            request_data={
                "config_path": config_path,
                "return_to_desktop": return_desktop,
                "isToken": request.isToken,
                "reDataUrl": request.reDataUrl,
                "method": request.method
            }
        )
        
        # 根据isToken参数决定返回方式
        if request.isToken:
            # 返回Token
            return returnTokenJson(steps_count=len(steps), details=results)
        else:
            # 如果提供了reDataUrl，发起HTTP请求
            if request.reDataUrl:
                try:
                    # 根据method类型发起请求
                    if request.method.upper() == "GET":
                        response = requests.get(request.reDataUrl, params=request.reParams)
                    elif request.method.upper() == "POST":
                        response = requests.post(request.reDataUrl, json=request.reParams)
                    elif request.method.upper() == "PUT":
                        response = requests.put(request.reDataUrl, json=request.reParams)
                    elif request.method.upper() == "DELETE":
                        response = requests.delete(request.reDataUrl, params=request.reParams)
                    else:
                        return returnErrorJson(f"不支持的HTTP方法: {request.method}", 400)
                    
                    # 检查响应状态
                    if response.status_code == 200:
                        try:
                            data = response.json()
                            return returnDataJson(data)
                        except json.JSONDecodeError:
                            # 如果不是JSON，返回文本
                            return returnDataJson({"content": response.text})
                    else:
                        return returnErrorJson(f"HTTP请求失败: {response.status_code} - {response.text}", response.status_code)
                        
                except requests.RequestException as e:
                    log_manager.add_log(
                        log_type="API_ERROR",
                        message=f"HTTP请求失败: {str(e)}",
                        source="API",
                        details={
                            "reDataUrl": request.reDataUrl,
                            "method": request.method,
                            "error": str(e)
                        }
                    )
                    return returnErrorJson(f"HTTP请求失败: {str(e)}")
            else:
                # 没有提供reDataUrl，返回执行结果
                return returnDataJson({
                    "config_file": config_file,
                    "steps_executed": len(steps),
                    "details": results
                })
        
    except json.JSONDecodeError:
        log_manager.add_log(
            log_type="API_ERROR",
            message=f"配置文件格式错误: {config_file}",
            source="API",
            details={"config_file": config_file, "endpoint": "/execute_config"}
        )
        return returnErrorJson(f"配置文件格式错误: {config_file}", 400)
    except Exception as e:
        log_manager.add_log(
            log_type="API_ERROR",
            message=f"API执行失败: {str(e)}",
            source="API",
            details={
                "config_file": config_file,
                "endpoint": "/execute_config",
                "error": str(e)
            }
        )
        return returnErrorJson(f"执行失败: {str(e)}")

@app.get("/shutdown")
async def shutdown():
    import signal
    os.kill(os.getpid(), signal.SIGTERM)
    return {"status": "shutting down"}

# 全局变量
server_thread = None
server = None
server_running = False
shutdown_event = threading.Event()
server_error_msg = None


def returnTokenJson(steps_count=0, details=None):
    """返回标准的Token JSON响应"""
    # 获取剪切板的数据
    token = clipboard.paste()
    
    return JSONResponse({
        "code": 200,
        "status": "success",
        "token": token,
        "message": "自动化执行成功",
        "steps_executed": steps_count,
        "details": details if details else [],
        "timestamp": datetime.now().isoformat()
    })

def returnDataJson(data):
    """返回标准的数据 JSON 响应"""
    return JSONResponse({
        "code": 200,
        "status": "success",
        "data": data,
        "message": "请求成功",
        "timestamp": datetime.now().isoformat()
    })

def returnErrorJson(message, code=500):
    """返回标准的错误 JSON 响应"""
    return JSONResponse(
        status_code=code,
        content={
            "code": code,
            "status": "error",
            "message": message,
            "timestamp": datetime.now().isoformat()
        }
    )

def check_port_available(port):
    """检查端口是否可用"""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(1)
            result = s.connect_ex(('localhost', port))
            return result != 0
    except:
        return False

def start_server_thread():
    """在独立线程中运行FastAPI服务器"""
    global server, server_running, server_error_msg
    
    try:
        # 启动防锁屏功能
        screen_keeper.start_keep_alive("api")
        print("已启动防锁屏功能")
        
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        if not check_port_available(9897):
            server_error_msg = "端口9897已被占用"
            return
        
        # 使用最简单的配置
        config = uvicorn.Config(
            app=app,
            host="0.0.0.0",
            port=9897,
            log_level="error",  # 只显示错误
            access_log=False,
            use_colors=False,
            log_config=None,
            server_header=False,
            date_header=False
        )
        
        server = uvicorn.Server(config)
        server_running = True
        server_error_msg = None
        
        loop.run_until_complete(server.serve())
        
    except Exception as e:
        server_error_msg = f"服务器错误: {str(e)}"
    finally:
        server_running = False
        # 停止防锁屏功能
        screen_keeper.stop_keep_alive()
        print("已停止防锁屏功能")
        try:
            loop.close()
        except:
            pass

def start_api_server():
    """启动API服务器"""
    global server_thread, server_running, server_error_msg
    
    if server_running:
        return True
    
    try:
        server_error_msg = None
        
        if not check_port_available(9897):
            server_error_msg = "端口9897已被占用"
            return False
        
        shutdown_event.clear()
        
        server_thread = threading.Thread(target=start_server_thread, daemon=True)
        server_thread.start()
        
        for i in range(5):
            time.sleep(1)
            if server_running:
                return True
            if server_error_msg:
                return False
        
        if not server_running:
            server_error_msg = "服务器启动超时"
            return False
            
        return server_running
    except Exception as e:
        server_error_msg = f"启动失败: {str(e)}"
        return False

def stop_api_server():
    """停止API服务器"""
    global server, server_thread, server_running
    
    if not server_running:
        return
    
    try:
        if server:
            server.should_exit = True
            server_running = False
            shutdown_event.set()
            
            if server_thread and server_thread.is_alive():
                server_thread.join(timeout=5)
                
        return True
    except:
        return False

def is_server_running():
    return server_running

def get_server_error():
    return server_error_msg

if __name__ == "__main__":
    print("自动化服务已启动")
    print(f"地址: http://localhost:9897")
    print(f"文档: http://localhost:9897/docs")
    uvicorn.run(app, host="0.0.0.0", port=9897, log_level="error")