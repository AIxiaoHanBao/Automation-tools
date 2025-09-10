"""
独立的服务运行脚本
用于被主程序通过subprocess调用
"""

import sys
import os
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
import requests
from screen_keeper import screen_keeper, is_locked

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
    """执行自动化步骤
    
    Args:
        steps: 步骤列表
        return_to_desktop: 是否先返回桌面（默认True）
    """
    results = []
    
    # 根据参数决定是否返回桌面
    if return_to_desktop:
        print(f"[DEBUG] 正在返回桌面...")
        # 使用Windows Shell COM对象来显示桌面
        try:
            # 创建Shell对象
            shell = win32com.client.Dispatch("Shell.Application")
            # 使用MinimizeAll方法最小化所有窗口，显示桌面
            shell.MinimizeAll()
            time.sleep(1)  # 等待桌面完全显示
            results.append("已成功切换到桌面")
            print(f"[DEBUG] 已成功切换到桌面")
        except Exception as e:
            print(f"[DEBUG] 使用Shell切换失败，尝试备用方法: {str(e)}")
            try:
                # 备用方法1：使用Win+D
                pyautogui.hotkey('win', 'd')
                time.sleep(1.5)
                results.append("已返回桌面（备用方法）")
            except:
                # 备用方法2：使用Win+M最小化所有窗口
                print(f"[DEBUG] 尝试最小化所有窗口...")
                pyautogui.hotkey('win', 'm')
                time.sleep(1.5)
                results.append("已最小化所有窗口")
        print(f"[DEBUG] 已返回桌面")
    else:
        print(f"[DEBUG] 跳过返回桌面步骤")
    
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
                    # 处理组合键
                    keys = []
                    for k in action_str.split('+'):
                        key = k.strip().lower()
                        # 处理特殊键名映射
                        if key == 'ctrl' or key == 'control':
                            key = 'ctrl'
                        elif key == 'win' or key == 'windows' or key == 'super':
                            key = 'win'
                        elif key == 'alt':
                            key = 'alt'
                        elif key == 'shift':
                            key = 'shift'
                        elif key == 'cmd' or key == 'command':
                            key = 'cmd'
                        keys.append(key)
                    
                    print(f"[DEBUG] 执行组合键: {' + '.join(keys)}")
                    pyautogui.hotkey(*keys)
                    results.append(f"组合键: {' + '.join(keys)}")
                else:
                    # 单个按键
                    key = action_str.lower()
                    print(f"[DEBUG] 执行单键: {key}")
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
                        
            # 应用间隔
            interval = float(step.get('interval', 1))
            time.sleep(interval)
            
        except Exception as e:
            results.append(f"错误: {str(e)}")
            
    return results

@app.get("/")
async def root():
    """API首页"""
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
    """服务状态"""
    # 检查当前配置文件
    current_config_file = "current_automation_config.json"
    default_config_file = "automation_config.json"
    
    using_current = os.path.exists(current_config_file)
    config_file = current_config_file if using_current else default_config_file
    config_loaded = os.path.exists(config_file)
    
    # 获取配置信息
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
    """执行当前PyQt中加载的配置并返回token"""
    # 检查是否锁屏
    if is_locked():
        return returnErrorJson("系统已锁屏，无法执行自动化操作", 503)
    
    # 优先使用PyQt保存的当前配置文件
    current_config_file = "current_automation_config.json"
    config_file = current_config_file if os.path.exists(current_config_file) else "automation_config.json"
    
    if not os.path.exists(config_file):
        return returnErrorJson("未找到配置文件，请先在GUI中加载配置", 404)
        
    try:
        # 加载配置文件
        with open(config_file, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        steps = config.get('steps', [])
        # 强制返回桌面
        print(f"[DEBUG] /getToken 端点被调用，强制返回桌面")
        results = execute_automation_steps(steps, return_to_desktop=True)
        
        print(f"[DEBUG] 读取剪贴板内容")
        
        # 记录API调用日志
        log_manager.add_api_call_log(
            endpoint="/getToken",
            config_file=config_file,
            steps_count=len(steps),
            results=results,
            request_data={"return_to_desktop": True}
        )
        
        return returnTokenJson(steps_count=len(steps), details=results)
        
    except Exception as e:
        # 记录错误日志
        log_manager.add_log(
            log_type="API_ERROR",
            message=f"API调用失败: /getToken - {str(e)}",
            source="API",
            details={"config_file": config_file, "error": str(e)}
        )
        return returnErrorJson(f"执行失败: {str(e)}")

@app.post("/execute_config")
async def execute_config(request: ExecuteConfigRequest):
    """
    执行指定路径的配置文件
    
    Args:
        request: 包含配置文件路径的请求
    
    Returns:
        执行结果
    """
    # 检查是否锁屏
    if is_locked():
        return returnErrorJson("系统已锁屏，无法执行自动化操作", 503)
    
    config_path = request.config_path
    
    # 查找配置文件
    if not os.path.isabs(config_path):
        # 如果是相对路径，从当前目录开始查找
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
            # 记录错误日志
            log_manager.add_log(
                log_type="API_ERROR",
                message=f"配置文件未找到: {config_path}",
                source="API",
                details={"config_path": config_path, "endpoint": "/execute_config"}
            )
            return returnErrorJson(f"配置文件未找到: {config_path}", 404)
    else:
        if not os.path.exists(config_path):
            # 记录错误日志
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
        print(f"[DEBUG] /execute_config 端点被调用，return_to_desktop={return_desktop}")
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
        # 记录错误日志
        log_manager.add_log(
            log_type="API_ERROR",
            message=f"配置文件格式错误: {config_file}",
            source="API",
            details={"config_file": config_file, "endpoint": "/execute_config"}
        )
        return returnErrorJson(f"配置文件格式错误: {config_file}", 400)
    except Exception as e:
        # 记录错误日志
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

@app.get("/logs")
async def get_logs(log_type: Optional[str] = None, count: int = 100):
    """
    获取日志记录
    
    Args:
        log_type: 日志类型过滤 (TEST_RUN, API_CALL, ERROR等)
        count: 返回的日志数量
    
    Returns:
        日志列表
    """
    try:
        if log_type:
            logs = log_manager.get_logs_by_type(log_type, count)
        else:
            logs = log_manager.get_recent_logs(count)
        
        return {
            "status": "success",
            "count": len(logs),
            "logs": logs
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/logs/stats")
async def get_log_stats():
    """
    获取日志统计信息
    
    Returns:
        日志统计信息
    """
    try:
        stats = log_manager.get_log_stats()
        return {
            "status": "success",
            "stats": stats
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/logs/old")
async def clear_old_logs(days: int = 30):
    """
    清理旧日志
    
    Args:
        days: 保留最近多少天的日志
    
    Returns:
        清理结果
    """
    try:
        log_manager.clear_old_logs(days)
        return {
            "status": "success",
            "message": f"已清理{days}天前的日志"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/shutdown")
async def shutdown():
    """关闭服务"""
    import os
    import signal
    os.kill(os.getpid(), signal.SIGTERM)
    return {"status": "shutting down"}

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

import threading
import asyncio
import socket
import traceback

# 全局变量用于控制服务器
server_thread = None
server = None
server_running = False
shutdown_event = threading.Event()
server_error_msg = None

def check_port_available(port):
    """检查端口是否可用"""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(1)
            result = s.connect_ex(('localhost', port))
            return result != 0  # 如果连接失败，说明端口可用
    except Exception as e:
        print(f"检查端口时出错: {e}")
        return False

def start_server_thread():
    """在独立线程中运行FastAPI服务器"""
    global server, server_running, server_error_msg
    
    try:
        # 启动防锁屏功能
        screen_keeper.start_keep_alive("api")
        print("已启动防锁屏功能")
        
        # 修复打包后的stdout问题
        import sys
        import io
        if sys.stdout is None:
            sys.stdout = io.StringIO()
        if sys.stderr is None:
            sys.stderr = io.StringIO()
        
        # 创建新的事件循环
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        # 检查端口是否可用
        if not check_port_available(9897):
            server_error_msg = "端口9897已被占用，请关闭占用该端口的程序"
            print(f"错误: {server_error_msg}")
            return
        
        # 自定义日志配置，避免isatty错误
        import logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[logging.StreamHandler()]
        )
        
        config = uvicorn.Config(
            app=app, 
            host="0.0.0.0", 
            port=9897, 
            log_level="warning",  # 降低日志级别
            loop="asyncio",
            access_log=False,  # 关闭访问日志
            use_colors=False,  # 关闭彩色输出
            log_config=None  # 使用自定义日志配置
        )
        server = uvicorn.Server(config)
        server_running = True
        server_error_msg = None
        
        print("=" * 50)
        print("自动化服务已启动")
        print(f"地址: http://localhost:9897")
        print(f"文档: http://localhost:9897/docs")
        print("=" * 50)
        
        # 运行服务器
        loop.run_until_complete(server.serve())
        
    except Exception as e:
        server_error_msg = f"服务器错误: {str(e)}\n{traceback.format_exc()}"
        print(server_error_msg)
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
    """启动API服务器（供外部调用）"""
    global server_thread, server_running, shutdown_event, server_error_msg
    
    if server_running:
        print("服务器已在运行")
        return True
    
    try:
        # 重置错误信息
        server_error_msg = None
        
        # 检查端口
        if not check_port_available(9897):
            server_error_msg = "端口9897已被占用"
            print(f"错误: {server_error_msg}")
            return False
        
        # 重置关闭事件
        shutdown_event.clear()
        
        # 创建并启动服务器线程
        server_thread = threading.Thread(target=start_server_thread, daemon=True)
        server_thread.start()
        
        # 等待服务器启动，给更多时间
        for i in range(5):  # 最多等待5秒
            time.sleep(1)
            if server_running:
                print("服务器启动成功")
                return True
            if server_error_msg:
                print(f"服务器启动失败: {server_error_msg}")
                return False
        
        # 超时
        if not server_running:
            server_error_msg = "服务器启动超时"
            print(server_error_msg)
            return False
            
        return server_running
    except Exception as e:
        server_error_msg = f"启动服务器失败: {str(e)}\n{traceback.format_exc()}"
        print(server_error_msg)
        return False

def get_server_error():
    """获取服务器错误信息"""
    return server_error_msg

def stop_api_server():
    """停止API服务器（供外部调用）"""
    global server, server_thread, server_running, shutdown_event
    
    if not server_running:
        print("服务器未运行")
        return
    
    try:
        if server:
            # 设置关闭标志
            server.should_exit = True
            server_running = False
            
            # 设置关闭事件
            shutdown_event.set()
            
            # 等待线程结束
            if server_thread and server_thread.is_alive():
                server_thread.join(timeout=5)
            
            print("服务器已停止")
            return True
    except Exception as e:
        print(f"停止服务器失败: {e}")
        return False

def is_server_running():
    """检查服务器是否在运行"""
    return server_running

if __name__ == "__main__":
    # 作为独立脚本运行时
    print("=" * 50)
    print("自动化服务已启动")
    print(f"地址: http://localhost:9897")
    print(f"文档: http://localhost:9897/docs")
    print("=" * 50)
    
    uvicorn.run(app, host="0.0.0.0", port=9897, log_level="info")