# 桌面自动化工具 (Desktop Automation Tool)

## 项目概述

这是一个基于 PyQt5 和 FastAPI 的桌面自动化工具，提供图形界面和 HTTP API 两种方式来执行自动化任务。该工具可以模拟鼠标点击、键盘输入、图像识别等操作，支持保存和加载自动化配置，并提供详细的日志记录功能。

### 主要特性

- 🖱️ **鼠标操作**：支持单击、双击、右击等操作
- ⌨️ **键盘操作**：支持文本输入、快捷键、组合键
- 🖼️ **图像识别**：基于图片查找并点击屏幕元素
- 🌐 **HTTP API**：提供 RESTful API 接口，支持远程调用
- 📝 **配置管理**：支持保存/加载 JSON 格式的自动化配置
- 📊 **日志系统**：完整的操作日志和 API 调用记录
- 🔄 **双重运行模式**：GUI 模式和独立服务模式

## 文件说明

### 核心文件

#### 1. `automation_service.py` - 主程序界面
主要的 PyQt5 GUI 应用程序，提供可视化操作界面。

**功能特点：**
- 步骤构建器：通过表格管理自动化步骤序列
- 实时日志查看器：显示执行进度和结果
- 服务控制面板：启动/停止 API 服务器
- 配置文件管理：保存/加载 JSON 配置
- 截图功能：捕获屏幕用于图像识别

**主要组件：**
- `AutomationService` 类：主窗口界面
- `AutomationWorker` 类：后台执行线程
- `LogViewer` 类：日志查看组件

#### 2. `server_runner.py` - API 服务器（标准版）
独立的 FastAPI 服务器，可作为子进程运行或独立启动。

**功能特点：**
- RESTful API 接口
- 支持配置文件执行
- 集成日志管理
- 端口检测和管理

#### 3. `server_runner_safe.py` - API 服务器（安全版）
专门为打包环境优化的服务器版本，处理了各种兼容性问题。

**特殊处理：**
- 修复 stdout/stderr 问题
- 禁用彩色输出
- 环境变量优化
- 更稳定的错误处理

#### 4. `log_manager.py` - 日志管理器
统一的日志管理系统，处理所有日志记录和查询。

**功能特点：**
- JSON 格式持久化存储
- 多种日志类型支持
- 日志查询和统计
- 自动清理旧日志

## API 接口文档

### 基础信息

- **默认端口**: 9897
- **API 文档**: http://localhost:9897/docs
- **基础 URL**: http://localhost:9897

### 接口列表

#### 1. GET `/` - 服务首页
返回 API 服务基本信息和可用端点列表。

#### 2. GET `/status` - 服务状态
获取服务运行状态和当前配置信息。

**响应示例：**
```json
{
    "status": "online",
    "timestamp": "2024-01-01T12:00:00",
    "config_loaded": true,
    "config_file": "current_automation_config.json",
    "steps_count": 5
}
```

#### 3. GET `/getToken` - 执行默认配置
执行当前加载的配置文件，并从剪贴板获取 token 返回。

**响应示例：**
```json
{
    "code": 200,
    "status": "success",
    "token": "从剪贴板获取的内容",
    "message": "自动化执行成功",
    "steps_executed": 5,
    "details": ["步骤1完成", "步骤2完成"]
}
```

#### 4. POST `/execute_config` - 执行指定配置

**请求参数：**
```json
{
    "config_path": "config.json",
    "return_to_desktop": true,
    "isToken": false,
    "reDataUrl": "http://api.example.com/data",
    "reParams": {"key": "value"},
    "method": "POST"
}
```

**参数说明：**
- `config_path` (必需): 配置文件路径
- `return_to_desktop` (可选): 是否先返回桌面，默认 true
- `isToken` (可选): 是否返回 token，默认 false
- `reDataUrl` (可选): 执行后请求的 URL
- `reParams` (可选): HTTP 请求参数
- `method` (可选): HTTP 请求方法，默认 GET

### 统一返回格式

#### 成功响应
```json
{
    "code": 200,
    "status": "success",
    "data/token": "...",
    "message": "请求成功",
    "timestamp": "2024-01-01T12:00:00"
}
```

#### 错误响应
```json
{
    "code": 500,
    "status": "error",
    "message": "错误信息",
    "timestamp": "2024-01-01T12:00:00"
}
```

## 配置文件格式

配置文件采用 JSON 格式，包含步骤数组和元信息：

```json
{
    "source_file": "登录流程.json",
    "steps": [
        {
            "type": "鼠标单击",
            "action": "500,300",
            "interval": 1
        },
        {
            "type": "键盘输入",
            "action": "用户名",
            "interval": 0.5
        },
        {
            "type": "键盘事件",
            "action": "tab",
            "interval": 0.5
        },
        {
            "type": "图片单击",
            "action": "login_button.png",
            "interval": 2
        }
    ]
}
```

### 支持的步骤类型

| 类型 | 中文名 | 说明 | action 格式 |
|------|--------|------|-------------|
| Mouse Click | 鼠标单击 | 在指定坐标单击 | "x,y" |
| Mouse Double Click | 鼠标双击 | 在指定坐标双击 | "x,y" |
| Mouse Right Click | 鼠标右击 | 在指定坐标右击 | "x,y" |
| Keyboard Input | 键盘输入 | 输入文本内容 | "文本内容" |
| Keyboard Event | 键盘事件 | 按键或组合键 | "key" 或 "ctrl+c" |
| Wait | 等待 | 延时等待 | "秒数" |
| Open Browser | 打开网址 | 打开浏览器访问 URL | "http://..." |
| Image Click | 图片单击 | 识别并点击图片 | "图片文件名" |
| Image Double Click | 图片双击 | 识别并双击图片 | "图片文件名" |

## 使用指南

### 快速开始

#### 1. 启动 GUI 程序
```bash
python automation_service.py
```

#### 2. 独立启动 API 服务器
```bash
python server_runner.py
```

#### 3. 查看端口占用
```bash
netstat -ano | findstr :9897
```

### GUI 操作流程

1. **创建自动化步骤**
   - 点击"添加步骤"按钮
   - 选择步骤类型（鼠标、键盘、等待等）
   - 设置动作参数和间隔时间

2. **截图功能**
   - 点击"截图"按钮
   - 框选需要识别的区域
   - 图片自动保存到 `img/` 目录

3. **保存配置**
   - 点击"保存配置"
   - 选择保存位置和文件名
   - 配置以 JSON 格式保存

4. **执行自动化**
   - 点击"测试运行"执行当前配置
   - 查看日志窗口了解执行进度

5. **启动 API 服务**
   - 点击"启动服务"按钮
   - 服务运行在 http://localhost:9897
   - 可通过 API 远程调用

### API 调用示例

#### Python 示例
```python
import requests

# 执行配置文件
response = requests.post('http://localhost:9897/execute_config', json={
    'config_path': 'login_config.json',
    'isToken': True
})

if response.status_code == 200:
    data = response.json()
    print(f"Token: {data['token']}")
```

#### cURL 示例
```bash
# 获取服务状态
curl http://localhost:9897/status

# 执行默认配置
curl http://localhost:9897/getToken

# 执行指定配置
curl -X POST http://localhost:9897/execute_config \
  -H "Content-Type: application/json" \
  -d '{"config_path": "config.json", "isToken": true}'
```

## 日志系统

### 日志类型

- **TEST_RUN**: GUI 测试运行记录
- **API_CALL**: API 调用记录
- **CONFIG_SAVE**: 配置保存记录
- **CONFIG_LOAD**: 配置加载记录
- **SERVICE_START**: 服务启动记录
- **SERVICE_STOP**: 服务停止记录
- **ERROR**: 错误记录
- **API_ERROR**: API 错误记录

### 日志文件位置

日志文件保存在 `automation_logs.json`，采用 JSON 格式便于查询和分析。

## 注意事项

1. **图片识别**
   - 图片文件需要放在 `img/` 目录下
   - 识别置信度设置为 0.8
   - 建议使用清晰、特征明显的截图

2. **权限要求**
   - 需要屏幕录制权限（macOS）
   - 需要辅助功能权限（macOS）
   - Windows 可能需要管理员权限

3. **端口冲突**
   - 默认使用 9897 端口
   - 如端口被占用，需要先关闭占用程序

4. **打包注意**
   - 使用 `server_runner_safe.py` 进行打包
   - 已处理 stdout/stderr 兼容性问题

## 依赖要求

```txt
PyQt5>=5.15.0
pyautogui>=0.9.50
fastapi>=0.68.0
uvicorn>=0.15.0
Pillow>=8.0.0
psutil>=5.8.0
pywin32>=301 (Windows)
requests>=2.26.0
clipboard>=0.0.4
```

## 故障排查

### 常见问题

1. **服务无法启动**
   - 检查端口 9897 是否被占用
   - 使用 `netstat -ano | findstr :9897` 查看

2. **图片识别失败**
   - 确认图片文件存在于 `img/` 目录
   - 检查屏幕分辨率是否发生变化
   - 尝试重新截图

3. **自动化执行中断**
   - 检查是否有弹窗干扰
   - 确认坐标位置正确
   - 增加步骤间隔时间

## 开发说明

### 扩展步骤类型

在 `execute_automation_steps` 函数中添加新的步骤类型处理：

```python
elif step_type in ['新类型', 'New Type']:
    # 处理逻辑
    results.append(f"执行: 新类型")
```

### 添加新的 API 接口

在 `server_runner.py` 中添加新的路由：

```python
@app.post("/new_endpoint")
async def new_endpoint(request: RequestModel):
    # 处理逻辑
    return returnDataJson(result)
```

## 许可证

本项目仅供学习和个人使用。

## 作者

Aixiaohanbao@gmail.com

---

更新日期：2025