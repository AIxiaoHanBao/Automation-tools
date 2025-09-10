import sys
import json
import os
import threading
import pyautogui
import time
import webbrowser
import shutil
from PIL import Image, ImageGrab
import win32com.client
from log_manager import log_manager
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QPushButton, QTableWidget, QTableWidgetItem,
                             QLabel, QSpinBox, QComboBox, QFileDialog, QMessageBox,
                             QHeaderView, QGroupBox, QTextEdit, QSplitter, QRadioButton,
                             QButtonGroup, QShortcut, QLineEdit, QRubberBand, QCheckBox)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QTimer, QRect, QPoint
from PyQt5.QtGui import QFont, QPalette, QColor, QIcon, QKeySequence, QPixmap, QPainter, QCursor
# 导入server_runner模块，用于启动和停止API服务
try:
    # 尝试导入，如果失败则使用安全版本
    import server_runner
except:
    try:
        import server_runner_safe as server_runner
    except:
        server_runner = None
from datetime import datetime
from screen_keeper import screen_keeper

# FastAPI服务已移至独立的server_runner.py文件

class AutomationWorker(QThread):
    """Worker thread for executing automation steps"""
    log_signal = pyqtSignal(str)
    
    def __init__(self, steps):
        super().__init__()
        self.steps = steps
        self.execution_results = []
        
    def run(self):
        try:
            # 记录开始执行
            start_time = time.time()
            
            # 始终先返回桌面
            self.log_signal.emit("正在返回桌面...")
            self.execution_results.append("正在返回桌面...")
            # 使用Windows Shell COM对象来显示桌面
            try:
                # 创建Shell对象
                shell = win32com.client.Dispatch("Shell.Application")
                # 使用MinimizeAll方法最小化所有窗口，显示桌面
                shell.MinimizeAll()
                time.sleep(1)  # 等待桌面完全显示
                self.log_signal.emit("已成功切换到桌面")
                self.execution_results.append("已成功切换到桌面")
            except Exception as e:
                error_msg = f"使用Shell切换失败，尝试备用方法: {str(e)}"
                self.log_signal.emit(error_msg)
                self.execution_results.append(error_msg)
                try:
                    # 备用方法1：使用Win+D
                    pyautogui.hotkey('win', 'd')
                    time.sleep(1.5)
                except:
                    # 备用方法2：使用Win+M最小化所有窗口
                    self.log_signal.emit("尝试最小化所有窗口...")
                    self.execution_results.append("尝试最小化所有窗口...")
                    pyautogui.hotkey('win', 'm')
                    time.sleep(1.5)
            self.log_signal.emit("已返回桌面")
            self.execution_results.append("已返回桌面")
            
            # Execute each step
            for i, step in enumerate(self.steps, 1):
                step_msg = f"执行步骤 {i}: {step['action']} - {step['type']}"
                self.log_signal.emit(step_msg)
                self.execution_results.append(step_msg)
                
                if step['type'] in ['Mouse Click', '鼠标单击']:
                    x, y = map(int, step['action'].split(','))
                    pyautogui.click(x, y)
                elif step['type'] in ['Mouse Double Click', '鼠标双击']:
                    x, y = map(int, step['action'].split(','))
                    pyautogui.doubleClick(x, y)
                elif step['type'] in ['Mouse Right Click', '鼠标右击']:
                    x, y = map(int, step['action'].split(','))
                    pyautogui.rightClick(x, y)
                elif step['type'] in ['Keyboard Input', '键盘输入']:
                    pyautogui.write(step['action'])
                elif step['type'] in ['Keyboard Event', '键盘事件']:
                    # Handle keyboard events with support for single keys and combinations
                    action_str = step['action'].strip()
                    if '+' in action_str:
                        # Multiple keys combination (e.g., ctrl+v, ctrl+shift+s, win+tab)
                        keys = []
                        for k in action_str.split('+'):
                            key = k.strip().lower()
                            # 处理特殊键名映射
                            if key == 'ctrl':
                                key = 'ctrl'
                            elif key == 'control':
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
                        
                        self.log_signal.emit(f"执行组合键: {' + '.join(keys)}")
                        pyautogui.hotkey(*keys)
                    else:
                        # Single key (e.g., F12, enter, tab)
                        key = action_str.lower()
                        self.log_signal.emit(f"执行单键: {key}")
                        pyautogui.press(key)
                elif step['type'] in ['Keyboard Hotkey', '快捷键']:
                    # Keep for backward compatibility
                    keys = []
                    for k in step['action'].split('+'):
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
                        keys.append(key)
                    
                    self.log_signal.emit(f"执行快捷键: {' + '.join(keys)}")
                    pyautogui.hotkey(*keys)
                elif step['type'] in ['Wait', '等待']:
                    time.sleep(float(step['action']))
                elif step['type'] in ['Open Browser', '打开网址']:
                    webbrowser.open(step['action'])
                elif step['type'] in ['Image Click', '图片点击', '图片单击']:
                    # Look for image in img folder
                    img_path = os.path.join('img', step['action'])
                    if os.path.exists(img_path):
                        location = pyautogui.locateOnScreen(img_path, confidence=0.8)
                        if location:
                            center = pyautogui.center(location)
                            pyautogui.click(center)
                            self.log_signal.emit(f"找到并单击图片: {step['action']}")
                        else:
                            self.log_signal.emit(f"未找到图片: {step['action']}")
                    else:
                        self.log_signal.emit(f"图片文件不存在: {img_path}")
                elif step['type'] in ['Image Double Click', '图片双击']:
                    # Look for image in img folder
                    img_path = os.path.join('img', step['action'])
                    if os.path.exists(img_path):
                        location = pyautogui.locateOnScreen(img_path, confidence=0.8)
                        if location:
                            center = pyautogui.center(location)
                            pyautogui.doubleClick(center)
                            self.log_signal.emit(f"找到并双击图片: {step['action']}")
                        else:
                            self.log_signal.emit(f"未找到图片: {step['action']}")
                    else:
                        self.log_signal.emit(f"图片文件不存在: {img_path}")
                
                # Apply interval
                interval = float(step.get('interval', 1))
                time.sleep(interval)
                
            self.log_signal.emit("自动化执行完成！")
            self.execution_results.append("自动化执行完成！")
            
            # 记录执行时间
            execution_time = time.time() - start_time
            self.execution_results.append(f"总执行时间: {execution_time:.2f}秒")
            
            # 保存到日志
            log_manager.add_test_run_log(self.steps, self.execution_results)
            
        except Exception as e:
            error_msg = f"自动化执行错误: {str(e)}"
            self.log_signal.emit(error_msg)
            self.execution_results.append(error_msg)
            
            # 记录错误日志
            log_manager.add_log(
                log_type="ERROR",
                message=error_msg,
                source="GUI",
                details={"steps": self.steps, "error": str(e)}
            )

class ScreenshotOverlay(QWidget):
    """Overlay widget for screenshot region selection"""
    screenshot_taken = pyqtSignal(QPixmap)
    closed = pyqtSignal()
    
    def __init__(self):
        super().__init__()
        self.start_point = None
        self.end_point = None
        self.rubber_band = None
        self.screenshot = None
        self.screenshot_saved = False
        self.init_ui()
        
    def init_ui(self):
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowState(Qt.WindowFullScreen)
        self.setCursor(Qt.CrossCursor)
        
        # Take full screen screenshot
        screen = QApplication.primaryScreen()
        self.screenshot = screen.grabWindow(0)
        
        # Set semi-transparent background
        self.setStyleSheet("background-color: rgba(0, 0, 0, 100);")
        
    def paintEvent(self, event):
        if self.screenshot:
            painter = QPainter(self)
            painter.drawPixmap(self.rect(), self.screenshot)
            
            # Draw dark overlay
            painter.fillRect(self.rect(), QColor(0, 0, 0, 100))
            
            # Draw selection rectangle
            if self.start_point and self.end_point:
                rect = QRect(self.start_point, self.end_point).normalized()
                # Clear the selected area (show original screenshot)
                painter.setCompositionMode(QPainter.CompositionMode_SourceOver)
                painter.drawPixmap(rect, self.screenshot, rect)
                
                # Draw border
                pen = QPalette().color(QPalette.Highlight)
                pen = QColor(0, 120, 215)  # Windows selection color
                painter.setPen(pen)
                painter.drawRect(rect)
                
                # Draw size info
                size_text = f"{rect.width()} x {rect.height()}"
                painter.setPen(QColor(255, 255, 255))
                painter.drawText(rect.x() + 5, rect.y() - 5, size_text)
            else:
                # Draw hint text
                painter.setPen(QColor(255, 255, 255))
                painter.setFont(QFont("Microsoft YaHei", 14))
                hint_text = "按住鼠标左键拖动选择截图区域，ESC键取消"
                painter.drawText(self.rect().center() - QPoint(200, 0), hint_text)
    
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.start_point = event.pos()
            self.end_point = self.start_point
            self.update()
            
    def mouseMoveEvent(self, event):
        if self.start_point:
            self.end_point = event.pos()
            self.update()
            
    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self.start_point and self.end_point:
            rect = QRect(self.start_point, self.end_point).normalized()
            if rect.width() > 5 and rect.height() > 5:  # Minimum size check
                cropped = self.screenshot.copy(rect)
                self.screenshot_saved = True
                self.screenshot_taken.emit(cropped)
            self.close()
        elif event.button() == Qt.RightButton:
            self.close()  # Cancel on right click
            
    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.close()
    
    def closeEvent(self, event):
        if not self.screenshot_saved:
            self.closed.emit()
        super().closeEvent(event)

class PositionRecorder(QThread):
    """Thread for recording mouse position"""
    position_signal = pyqtSignal(int, int)
    status_signal = pyqtSignal(str)
    
    def __init__(self):
        super().__init__()
        self.recording = False
        
    def run(self):
        self.recording = True
        self.status_signal.emit("准备录制，请将鼠标移到目标位置...")
        time.sleep(2)  # Give user time to position mouse
        
        if self.recording:
            x, y = pyautogui.position()
            self.position_signal.emit(x, y)
            self.status_signal.emit(f"录制完成: {x},{y}")
    
    def stop_recording(self):
        self.recording = False

class AutomationService(QMainWindow):
    def __init__(self):
        super().__init__()
        self.config_file = "automation_config.json"
        self.server_running = False
        self.current_config = None
        self.position_recorder = None
        self.screenshot_overlay = None
        self.ensure_img_folder()
        self.init_ui()
        self.apply_styles()
        self.load_default_config()
    
    def ensure_img_folder(self):
        """Ensure img folder exists"""
        if not os.path.exists('img'):
            os.makedirs('img')
        
    def init_ui(self):
        self.setWindowTitle("自动化服务管理器")
        # 获取屏幕尺寸并调整窗口大小
        screen = QApplication.primaryScreen().geometry()
        # 设置窗口为屏幕的80%宽度和75%高度
        width = min(1200, int(screen.width() * 0.8))
        height = min(700, int(screen.height() * 0.75))
        # 居中显示
        x = (screen.width() - width) // 2
        y = (screen.height() - height) // 2
        self.setGeometry(x, y, width, height)
        # 设置最小尺寸
        self.setMinimumSize(900, 600)
        
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(10)  # Reduced spacing
        main_layout.setContentsMargins(15, 15, 15, 15)  # Reduced margins
        
        # Title
        title_label = QLabel("自动化服务控制中心")
        title_label.setAlignment(Qt.AlignCenter)
        title_font = QFont("Microsoft YaHei", 18, QFont.Bold)  # Reduced title size
        title_label.setFont(title_font)
        main_layout.addWidget(title_label)
        
        # Top control panel
        control_group = QGroupBox("服务控制")
        control_layout = QHBoxLayout()
        
        self.server_status_label = QLabel("● 服务状态：离线")
        self.server_status_label.setFont(QFont("Microsoft YaHei", 12))
        control_layout.addWidget(self.server_status_label)
        
        control_layout.addStretch()
        
        # 防锁屏选项
        self.prevent_lock_checkbox = QCheckBox("防止锁屏")
        self.prevent_lock_checkbox.setFont(QFont("Microsoft YaHei", 11))
        self.prevent_lock_checkbox.setToolTip("启用后将防止系统自动锁屏")
        self.prevent_lock_checkbox.stateChanged.connect(self.toggle_prevent_lock)
        control_layout.addWidget(self.prevent_lock_checkbox)
        
        self.start_server_btn = QPushButton("启动服务")
        self.start_server_btn.setFont(QFont("Microsoft YaHei", 12))
        self.start_server_btn.clicked.connect(self.toggle_server)
        control_layout.addWidget(self.start_server_btn)
        
        control_group.setLayout(control_layout)
        main_layout.addWidget(control_group)
        
        # Splitter for main content
        splitter = QSplitter(Qt.Vertical)
        splitter.setHandleWidth(5)  # Make splitter handle more visible
        
        # Configuration panel
        config_widget = QWidget()
        config_layout = QVBoxLayout(config_widget)
        
        # File operations
        file_group = QGroupBox("配置管理")
        file_layout = QHBoxLayout()
        
        self.new_config_btn = QPushButton("新建配置")
        self.new_config_btn.setFont(QFont("Microsoft YaHei", 11))
        self.new_config_btn.clicked.connect(self.new_config)
        file_layout.addWidget(self.new_config_btn)
        
        self.load_config_btn = QPushButton("加载配置")
        self.load_config_btn.setFont(QFont("Microsoft YaHei", 11))
        self.load_config_btn.clicked.connect(self.load_config)
        file_layout.addWidget(self.load_config_btn)
        
        self.save_config_btn = QPushButton("保存配置")
        self.save_config_btn.setFont(QFont("Microsoft YaHei", 11))
        self.save_config_btn.clicked.connect(self.save_config)
        file_layout.addWidget(self.save_config_btn)
        
        self.save_as_btn = QPushButton("另存为...")
        self.save_as_btn.setFont(QFont("Microsoft YaHei", 11))
        self.save_as_btn.clicked.connect(self.save_config_as)
        file_layout.addWidget(self.save_as_btn)
        
        file_layout.addStretch()
        
        self.config_label = QLabel("未加载配置")
        self.config_label.setFont(QFont("Microsoft YaHei", 11))
        file_layout.addWidget(self.config_label)
        
        file_group.setLayout(file_layout)
        config_layout.addWidget(file_group)
        
        # Step configuration
        step_group = QGroupBox("自动化步骤")
        step_layout = QVBoxLayout()
        
        # Quick position capture section
        capture_group = QGroupBox("快速捕获点位")
        capture_layout = QVBoxLayout()
        
        # Click type selection
        click_type_layout = QHBoxLayout()
        click_type_layout.addWidget(QLabel("点击类型:"))
        self.click_type_group = QButtonGroup()
        self.single_click_radio = QRadioButton("单击")
        self.single_click_radio.setFont(QFont("Microsoft YaHei", 11))
        self.single_click_radio.setChecked(True)
        self.double_click_radio = QRadioButton("双击")
        self.double_click_radio.setFont(QFont("Microsoft YaHei", 11))
        self.click_type_group.addButton(self.single_click_radio)
        self.click_type_group.addButton(self.double_click_radio)
        click_type_layout.addWidget(self.single_click_radio)
        click_type_layout.addWidget(self.double_click_radio)
        
        self.capture_btn = QPushButton("捕获屏幕点位 (2秒后)")
        self.capture_btn.setFont(QFont("Microsoft YaHei", 11))
        self.capture_btn.clicked.connect(self.capture_position)
        click_type_layout.addWidget(self.capture_btn)
        
        self.position_label = QLabel("当前位置: 未捕获")
        self.position_label.setFont(QFont("Microsoft YaHei", 11))
        click_type_layout.addWidget(self.position_label)
        
        click_type_layout.addStretch()
        capture_layout.addLayout(click_type_layout)
        
        # Screenshot section
        screenshot_layout = QHBoxLayout()
        self.screenshot_btn = QPushButton("区域截图")
        self.screenshot_btn.setFont(QFont("Microsoft YaHei", 11))
        self.screenshot_btn.clicked.connect(self.take_screenshot)
        screenshot_layout.addWidget(self.screenshot_btn)
        
        self.screenshot_label = QLabel("拖动选择区域截图")
        self.screenshot_label.setFont(QFont("Microsoft YaHei", 11))
        screenshot_layout.addWidget(self.screenshot_label)
        
        self.open_img_folder_btn = QPushButton("打开img文件夹")
        self.open_img_folder_btn.setFont(QFont("Microsoft YaHei", 11))
        self.open_img_folder_btn.clicked.connect(self.open_img_folder)
        screenshot_layout.addWidget(self.open_img_folder_btn)
        
        screenshot_layout.addStretch()
        capture_layout.addLayout(screenshot_layout)
        
        capture_group.setLayout(capture_layout)
        step_layout.addWidget(capture_group)
        
        # Add step controls
        add_step_layout = QHBoxLayout()
        
        add_step_layout.addWidget(QLabel("操作类型:"))
        self.action_type_combo = QComboBox()
        self.action_type_combo.setFont(QFont("Microsoft YaHei", 11))
        self.action_type_combo.addItems([
            "鼠标单击", "鼠标双击", "鼠标右击",
            "键盘输入", "键盘事件", "等待",
            "打开网址", "图片单击", "图片双击"
        ])
        add_step_layout.addWidget(self.action_type_combo)
        
        add_step_layout.addWidget(QLabel("操作内容:"))
        self.action_input = QComboBox()
        self.action_input.setEditable(True)
        self.action_input.setMinimumWidth(200)
        self.action_input.setFont(QFont("Microsoft YaHei", 11))
        add_step_layout.addWidget(self.action_input)
        
        # Add browse button for image selection
        self.browse_img_btn = QPushButton("选择图片")
        self.browse_img_btn.setFont(QFont("Microsoft YaHei", 11))
        self.browse_img_btn.clicked.connect(self.browse_image)
        self.browse_img_btn.setVisible(False)  # Hidden by default
        add_step_layout.addWidget(self.browse_img_btn)
        
        # Connect signals after all widgets are created
        self.update_action_hints()
        self.action_type_combo.currentTextChanged.connect(self.update_action_hints)
        
        add_step_layout.addWidget(QLabel("间隔(秒):"))
        self.interval_spin = QSpinBox()
        self.interval_spin.setRange(0, 60)
        self.interval_spin.setValue(1)
        self.interval_spin.setFont(QFont("Microsoft YaHei", 11))
        add_step_layout.addWidget(self.interval_spin)
        
        self.add_step_btn = QPushButton("添加步骤")
        self.add_step_btn.setFont(QFont("Microsoft YaHei", 11))
        self.add_step_btn.clicked.connect(self.add_step)
        add_step_layout.addWidget(self.add_step_btn)
        
        self.record_btn = QPushButton("录制位置")
        self.record_btn.setFont(QFont("Microsoft YaHei", 11))
        self.record_btn.clicked.connect(self.record_position)
        add_step_layout.addWidget(self.record_btn)
        
        add_step_layout.addStretch()
        step_layout.addLayout(add_step_layout)
        
        # Steps table
        self.steps_table = QTableWidget()
        self.steps_table.setColumnCount(5)
        self.steps_table.setHorizontalHeaderLabels(["序号", "操作类型", "操作内容", "间隔(秒)", "操作"])
        self.steps_table.horizontalHeader().setStretchLastSection(False)
        self.steps_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.steps_table.setFont(QFont("Microsoft YaHei", 11))
        self.steps_table.setMinimumHeight(200)  # Reduced minimum height for smaller screens
        self.steps_table.setAlternatingRowColors(True)  # Alternate row colors for better visibility
        self.steps_table.verticalHeader().setDefaultSectionSize(35)  # Set row height
        self.steps_table.verticalHeader().setVisible(False)  # Hide vertical header
        
        # Set column widths
        self.steps_table.setColumnWidth(0, 60)   # 序号
        self.steps_table.setColumnWidth(1, 120)  # 操作类型
        # Column 2 (操作内容) will stretch
        self.steps_table.setColumnWidth(3, 80)   # 间隔(秒)
        self.steps_table.setColumnWidth(4, 80)   # 操作
        
        step_layout.addWidget(self.steps_table)
        
        # Table control buttons
        table_control_layout = QHBoxLayout()
        
        self.move_up_btn = QPushButton("上移")
        self.move_up_btn.setFont(QFont("Microsoft YaHei", 11))
        self.move_up_btn.clicked.connect(self.move_step_up)
        table_control_layout.addWidget(self.move_up_btn)
        
        self.move_down_btn = QPushButton("下移")
        self.move_down_btn.setFont(QFont("Microsoft YaHei", 11))
        self.move_down_btn.clicked.connect(self.move_step_down)
        table_control_layout.addWidget(self.move_down_btn)
        
        self.delete_step_btn = QPushButton("删除选中")
        self.delete_step_btn.setFont(QFont("Microsoft YaHei", 11))
        self.delete_step_btn.clicked.connect(self.delete_step)
        table_control_layout.addWidget(self.delete_step_btn)
        
        self.clear_all_btn = QPushButton("清空所有")
        self.clear_all_btn.setFont(QFont("Microsoft YaHei", 11))
        self.clear_all_btn.clicked.connect(self.clear_all_steps)
        table_control_layout.addWidget(self.clear_all_btn)
        
        self.test_btn = QPushButton("测试运行")
        self.test_btn.setFont(QFont("Microsoft YaHei", 11))
        self.test_btn.clicked.connect(self.test_automation)
        table_control_layout.addWidget(self.test_btn)
        
        table_control_layout.addStretch()
        step_layout.addLayout(table_control_layout)
        
        step_group.setLayout(step_layout)
        config_layout.addWidget(step_group)
        
        splitter.addWidget(config_widget)
        
        # Set splitter sizes ratio (70% for config, 30% for log)
        splitter.setStretchFactor(0, 7)
        splitter.setStretchFactor(1, 3)
        
        # Log panel
        log_group = QGroupBox("执行日志")
        log_layout = QVBoxLayout()
        
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMinimumHeight(100)  # Set minimum height
        self.log_text.setMaximumHeight(200)  # Set maximum height
        self.log_text.setFont(QFont("Consolas", 10))
        log_layout.addWidget(self.log_text)
        
        log_control_layout = QHBoxLayout()
        clear_log_btn = QPushButton("清空日志")
        clear_log_btn.setFont(QFont("Microsoft YaHei", 11))
        clear_log_btn.clicked.connect(self.log_text.clear)
        log_control_layout.addWidget(clear_log_btn)
        log_control_layout.addStretch()
        log_layout.addLayout(log_control_layout)
        
        log_group.setLayout(log_layout)
        splitter.addWidget(log_group)
        
        # Set initial sizes for splitter (70% config, 30% log)
        total_height = height - 200  # Account for title and controls
        splitter.setSizes([int(total_height * 0.7), int(total_height * 0.3)])
        
        main_layout.addWidget(splitter)
        
        # Status bar
        self.statusBar().showMessage("就绪")
        self.statusBar().setFont(QFont("Microsoft YaHei", 10))
        
    def apply_styles(self):
        style = """
        QMainWindow {
            background-color: #f5f5f5;
        }
        
        QGroupBox {
            font-size: 14px;
            font-weight: bold;
            color: #333333;
            border: 1px solid #d0d0d0;
            border-radius: 8px;
            margin-top: 15px;
            padding-top: 15px;
            background-color: white;
        }
        
        QGroupBox::title {
            subcontrol-origin: margin;
            left: 15px;
            padding: 0 10px 0 10px;
            background-color: white;
        }
        
        QPushButton {
            background-color: #4285f4;
            color: white;
            border: none;
            border-radius: 6px;
            padding: 10px 20px;
            font-size: 13px;
            font-weight: 500;
            min-height: 36px;
        }
        
        QPushButton:hover {
            background-color: #3367d6;
        }
        
        QPushButton:pressed {
            background-color: #2851a3;
        }
        
        QPushButton[text="删除选中"], QPushButton[text="清空所有"], QPushButton[text="清空日志"] {
            background-color: #ea4335;
        }
        
        QPushButton[text="删除选中"]:hover, QPushButton[text="清空所有"]:hover, QPushButton[text="清空日志"]:hover {
            background-color: #d33b2c;
        }
        
        QPushButton[text="测试运行"], QPushButton[text="启动服务"] {
            background-color: #34a853;
        }
        
        QPushButton[text="测试运行"]:hover, QPushButton[text="启动服务"]:hover {
            background-color: #2d9142;
        }
        
        QPushButton[text="捕获屏幕点位 (2秒后)"] {
            background-color: #fbbc04;
            color: #333333;
        }
        
        QPushButton[text="捕获屏幕点位 (2秒后)"]:hover {
            background-color: #f9ab00;
        }
        
        QTableWidget {
            background-color: white;
            color: #333333;
            gridline-color: #e0e0e0;
            border: 1px solid #d0d0d0;
            border-radius: 6px;
            selection-background-color: #e3f2fd;
            selection-color: #333333;
            font-size: 12px;
        }
        
        QTableWidget::item {
            padding: 8px;
        }
        
        QHeaderView::section {
            background-color: #f8f9fa;
            color: #333333;
            border: none;
            border-bottom: 2px solid #e0e0e0;
            padding: 10px;
            font-weight: bold;
            font-size: 13px;
        }
        
        QLabel {
            color: #333333;
            font-size: 13px;
        }
        
        QComboBox, QSpinBox {
            background-color: white;
            color: #333333;
            border: 1px solid #d0d0d0;
            border-radius: 4px;
            padding: 8px;
            min-height: 30px;
            font-size: 13px;
        }
        
        QComboBox:focus, QSpinBox:focus {
            border: 2px solid #4285f4;
        }
        
        QComboBox::drop-down {
            border: none;
            width: 30px;
        }
        
        QComboBox::down-arrow {
            image: none;
            border-left: 5px solid transparent;
            border-right: 5px solid transparent;
            border-top: 5px solid #666666;
            margin-right: 10px;
        }
        
        QRadioButton {
            color: #333333;
            font-size: 13px;
            spacing: 8px;
        }
        
        QRadioButton::indicator {
            width: 18px;
            height: 18px;
        }
        
        QRadioButton::indicator:unchecked {
            border: 2px solid #d0d0d0;
            border-radius: 9px;
            background-color: white;
        }
        
        QRadioButton::indicator:checked {
            border: 2px solid #4285f4;
            border-radius: 9px;
            background-color: #4285f4;
        }
        
        QRadioButton::indicator:checked {
            image: none;
        }
        
        QTextEdit {
            background-color: #f8f9fa;
            color: #333333;
            border: 1px solid #d0d0d0;
            border-radius: 6px;
            font-family: "Consolas", "Microsoft YaHei", monospace;
            font-size: 12px;
            padding: 10px;
        }
        
        QStatusBar {
            background-color: white;
            color: #666666;
            border-top: 1px solid #e0e0e0;
            font-size: 12px;
        }
        
        QSplitter::handle {
            background-color: #e0e0e0;
            height: 2px;
        }
        """
        self.setStyleSheet(style)
        
    def update_action_hints(self):
        action_type = self.action_type_combo.currentText()
        self.action_input.clear()
        
        # Show/hide browse button for image types
        if "图片" in action_type:
            self.browse_img_btn.setVisible(True)
            # List images in img folder
            if os.path.exists('img'):
                images = [f for f in os.listdir('img') if f.endswith(('.png', '.jpg', '.jpeg', '.gif', '.bmp'))]
                if images:
                    self.action_input.addItems(images)
                else:
                    self.action_input.addItems(["请先截图或选择图片"])
            else:
                self.action_input.addItems(["img文件夹不存在"])
        else:
            self.browse_img_btn.setVisible(False)
            
            if "鼠标" in action_type and "图片" not in action_type:
                self.action_input.addItems(["100,200", "使用'录制位置'按钮"])
            elif action_type == "键盘输入":
                self.action_input.addItems(["Hello World", "user@example.com"])
            elif action_type == "键盘事件":
                self.action_input.addItems([
                    "F12", "enter", "tab", "esc",
                    "ctrl+v", "ctrl+c", "ctrl+a", "ctrl+s",
                    "ctrl+shift+s", "ctrl+shift+i", "alt+tab", "win+d"
                ])
            elif action_type == "等待":
                self.action_input.addItems(["1", "2", "5", "10"])
            elif action_type == "打开网址":
                self.action_input.addItems(["https://www.baidu.com", "https://www.google.com"])
            
    def capture_position(self):
        """Capture screen position and directly add to table"""
        reply = QMessageBox.information(self, "捕获位置", 
                              "点击确定后，您有2秒时间移动鼠标到目标位置。\n2秒后将自动捕获鼠标位置。",
                              QMessageBox.Ok | QMessageBox.Cancel)
        
        if reply == QMessageBox.Ok:
            self.capture_btn.setEnabled(False)
            self.capture_btn.setText("正在捕获...")
            
            self.position_recorder = PositionRecorder()
            self.position_recorder.position_signal.connect(self.on_position_captured)
            self.position_recorder.status_signal.connect(self.log)
            self.position_recorder.start()
        
    def on_position_captured(self, x, y):
        """Handle captured position"""
        self.position_label.setText(f"当前位置: {x},{y}")
        
        # Determine click type
        if self.single_click_radio.isChecked():
            action_type = "鼠标单击"
        else:
            action_type = "鼠标双击"
        
        # Add directly to table
        row_count = self.steps_table.rowCount()
        self.steps_table.insertRow(row_count)
        
        self.steps_table.setItem(row_count, 0, QTableWidgetItem(str(row_count + 1)))
        self.steps_table.setItem(row_count, 1, QTableWidgetItem(action_type))
        self.steps_table.setItem(row_count, 2, QTableWidgetItem(f"{x},{y}"))
        self.steps_table.setItem(row_count, 3, QTableWidgetItem("1"))
        self.steps_table.setItem(row_count, 4, QTableWidgetItem(""))
        
        self.log(f"捕获位置: {x},{y} - 已添加{action_type}步骤")
        
        # Re-enable button
        self.capture_btn.setEnabled(True)
        self.capture_btn.setText("捕获屏幕点位 (2秒后)")
            
    def record_position(self):
        reply = QMessageBox.information(self, "录制位置", 
                              "点击确定后，您有2秒时间移动鼠标到目标位置。\n2秒后将自动录制鼠标位置。",
                              QMessageBox.Ok | QMessageBox.Cancel)
        
        if reply == QMessageBox.Ok:
            self.record_btn.setEnabled(False)
            self.record_btn.setText("录制中...")
            
            QTimer.singleShot(2000, self.perform_record)
    
    def perform_record(self):
        """Perform the actual position recording"""
        x, y = pyautogui.position()
        self.action_input.setEditText(f"{x},{y}")
        self.log(f"录制位置: {x},{y}")
        
        # Re-enable button
        self.record_btn.setEnabled(True)
        self.record_btn.setText("录制位置")
    
    def take_screenshot(self):
        """Take screenshot with region selection"""
        try:
            # Hide main window
            self.hide()
            
            # Give time for window to hide
            QTimer.singleShot(200, self.show_screenshot_overlay)
            
        except Exception as e:
            self.show()
            QMessageBox.critical(self, "错误", f"截图失败: {str(e)}")
            self.log(f"截图错误: {str(e)}")
    
    def show_screenshot_overlay(self):
        """Show screenshot overlay for region selection"""
        self.screenshot_overlay = ScreenshotOverlay()
        self.screenshot_overlay.screenshot_taken.connect(self.save_screenshot)
        self.screenshot_overlay.closed.connect(self.on_screenshot_cancelled)
        self.screenshot_overlay.show()
    
    def on_screenshot_cancelled(self):
        """Handle screenshot cancellation"""
        self.show()
        self.log("截图已取消")
        
    def save_screenshot(self, pixmap):
        """Save the captured screenshot"""
        try:
            # Generate filename with timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"screenshot_{timestamp}.png"
            filepath = os.path.join('img', filename)
            
            # Save pixmap to file
            pixmap.save(filepath, 'PNG')
            
            self.log(f"截图已保存: {filename}")
            self.screenshot_label.setText(f"已保存: {filename}")
            
            # Automatically fill in the action input if image type is selected
            if "图片" in self.action_type_combo.currentText():
                self.action_input.setEditText(filename)
                self.update_action_hints()
                
            # Show main window again
            self.show()
            
            QMessageBox.information(self, "成功", f"截图已保存到:\n{filepath}\n\n已自动填充到操作内容")
            
        except Exception as e:
            self.show()
            QMessageBox.critical(self, "错误", f"保存截图失败: {str(e)}")
            self.log(f"保存截图错误: {str(e)}")
    
    def open_img_folder(self):
        """Open img folder in file explorer"""
        try:
            img_path = os.path.abspath('img')
            if os.path.exists(img_path):
                if sys.platform == 'win32':
                    os.startfile(img_path)
                elif sys.platform == 'darwin':
                    os.system(f'open "{img_path}"')
                else:
                    os.system(f'xdg-open "{img_path}"')
                self.log("打开img文件夹")
            else:
                QMessageBox.warning(self, "警告", "img文件夹不存在")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"打开文件夹失败: {str(e)}")
    
    def browse_image(self):
        """Browse and select image from img folder"""
        try:
            img_path = os.path.abspath('img')
            if not os.path.exists(img_path):
                os.makedirs(img_path)
            
            file_name, _ = QFileDialog.getOpenFileName(
                self, 
                "选择图片文件", 
                img_path, 
                "图片文件 (*.png *.jpg *.jpeg *.gif *.bmp);;所有文件 (*.*)"
            )
            
            if file_name:
                # Get just the filename if it's in the img folder
                if img_path in file_name:
                    filename = os.path.basename(file_name)
                else:
                    # Copy file to img folder if it's from elsewhere
                    filename = os.path.basename(file_name)
                    dest_path = os.path.join(img_path, filename)
                    if file_name != dest_path:
                        shutil.copy2(file_name, dest_path)
                        self.log(f"已复制图片到img文件夹: {filename}")
                
                self.action_input.setEditText(filename)
                self.log(f"已选择图片: {filename}")
                
        except Exception as e:
            QMessageBox.critical(self, "错误", f"选择图片失败: {str(e)}")
            self.log(f"选择图片错误: {str(e)}")
        
    def add_step(self):
        row_count = self.steps_table.rowCount()
        self.steps_table.insertRow(row_count)
        
        # Step number
        self.steps_table.setItem(row_count, 0, QTableWidgetItem(str(row_count + 1)))
        
        # Type
        self.steps_table.setItem(row_count, 1, QTableWidgetItem(self.action_type_combo.currentText()))
        
        # Action
        self.steps_table.setItem(row_count, 2, QTableWidgetItem(self.action_input.currentText()))
        
        # Interval
        self.steps_table.setItem(row_count, 3, QTableWidgetItem(str(self.interval_spin.value())))
        
        # Operations (placeholder)
        self.steps_table.setItem(row_count, 4, QTableWidgetItem(""))
        
        self.log(f"添加步骤: {self.action_type_combo.currentText()}")
        
        # 如果服务正在运行，更新当前配置
        if self.server_running:
            self.update_current_config()
        
    def move_step_up(self):
        current_row = self.steps_table.currentRow()
        if current_row > 0:
            self.swap_rows(current_row, current_row - 1)
            self.steps_table.setCurrentCell(current_row - 1, 0)
            self.update_step_numbers()
            
    def move_step_down(self):
        current_row = self.steps_table.currentRow()
        if current_row < self.steps_table.rowCount() - 1:
            self.swap_rows(current_row, current_row + 1)
            self.steps_table.setCurrentCell(current_row + 1, 0)
            self.update_step_numbers()
            
    def swap_rows(self, row1, row2):
        for col in range(1, self.steps_table.columnCount()):
            item1 = self.steps_table.takeItem(row1, col)
            item2 = self.steps_table.takeItem(row2, col)
            self.steps_table.setItem(row1, col, item2)
            self.steps_table.setItem(row2, col, item1)
            
    def update_step_numbers(self):
        for row in range(self.steps_table.rowCount()):
            self.steps_table.setItem(row, 0, QTableWidgetItem(str(row + 1)))
            
    def delete_step(self):
        current_row = self.steps_table.currentRow()
        if current_row >= 0:
            self.steps_table.removeRow(current_row)
            self.update_step_numbers()
            self.log(f"删除步骤 {current_row + 1}")
            
            # 如果服务正在运行，更新当前配置
            if self.server_running:
                self.update_current_config()
            
    def clear_all_steps(self):
        reply = QMessageBox.question(self, '清空所有', 
                                    '确定要清空所有步骤吗？',
                                    QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            self.steps_table.setRowCount(0)
            self.log("已清空所有步骤")
            
    def new_config(self):
        reply = QMessageBox.question(self, '新建配置',
                                    '创建新配置？未保存的更改将丢失。',
                                    QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            self.steps_table.setRowCount(0)
            self.config_file = None
            self.config_label.setText("新配置")
            self.log("创建新配置")
            
    def load_config(self):
        file_name, _ = QFileDialog.getOpenFileName(self, "加载配置", 
                                                  "", "JSON文件 (*.json)")
        if file_name:
            self.load_config_file(file_name)
            
    def load_config_file(self, file_name):
        try:
            with open(file_name, 'r') as f:
                config = json.load(f)
                
            self.steps_table.setRowCount(0)
            for step in config.get('steps', []):
                row = self.steps_table.rowCount()
                self.steps_table.insertRow(row)
                self.steps_table.setItem(row, 0, QTableWidgetItem(str(row + 1)))
                self.steps_table.setItem(row, 1, QTableWidgetItem(step['type']))
                self.steps_table.setItem(row, 2, QTableWidgetItem(step['action']))
                self.steps_table.setItem(row, 3, QTableWidgetItem(str(step.get('interval', 1))))
                self.steps_table.setItem(row, 4, QTableWidgetItem(""))
                
            self.config_file = file_name
            self.current_config = config
            self.config_label.setText(os.path.basename(file_name))
            self.log(f"加载配置: {file_name}")
            
            # 如果服务正在运行，更新当前配置
            if self.server_running:
                self.update_current_config()
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"加载配置失败: {str(e)}")
            self.log(f"加载配置错误: {str(e)}")
            
    def save_config(self):
        if not self.config_file:
            self.save_config_as()
        else:
            self.save_config_to_file(self.config_file)
            
    def save_config_as(self):
        file_name, _ = QFileDialog.getSaveFileName(self, "保存配置",
                                                  "automation_config.json",
                                                  "JSON文件 (*.json)")
        if file_name:
            self.save_config_to_file(file_name)
            self.config_file = file_name
            self.config_label.setText(os.path.basename(file_name))
            
    def save_config_to_file(self, file_name):
        try:
            steps = []
            for row in range(self.steps_table.rowCount()):
                step = {
                    'type': self.steps_table.item(row, 1).text(),
                    'action': self.steps_table.item(row, 2).text(),
                    'interval': self.steps_table.item(row, 3).text()
                }
                steps.append(step)
                
            config = {
                'version': '1.0',
                'created': datetime.now().isoformat(),
                'steps': steps
            }
            
            with open(file_name, 'w') as f:
                json.dump(config, f, indent=2)
                
            self.current_config = config
            self.log(f"保存配置: {file_name}")
            QMessageBox.information(self, "成功", "配置保存成功！")
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存配置失败: {str(e)}")
            self.log(f"保存配置错误: {str(e)}")
            
    def load_default_config(self):
        if os.path.exists(self.config_file):
            self.load_config_file(self.config_file)
        else:
            self.log("未找到默认配置。请创建新配置。")
            
    def test_automation(self):
        if self.steps_table.rowCount() == 0:
            QMessageBox.warning(self, "警告", "没有配置任何步骤！")
            return
            
        steps = []
        for row in range(self.steps_table.rowCount()):
            step = {
                'type': self.steps_table.item(row, 1).text(),
                'action': self.steps_table.item(row, 2).text(),
                'interval': self.steps_table.item(row, 3).text()
            }
            steps.append(step)
            
        self.worker = AutomationWorker(steps)
        self.worker.log_signal.connect(self.log)
        self.worker.start()
        
    def toggle_prevent_lock(self, state):
        """切换防锁屏功能"""
        if state == Qt.Checked:
            # 启用防锁屏
            screen_keeper.start_keep_alive("api")
            self.log_text.append("[系统] 已启用防锁屏功能")
            self.statusBar().showMessage("防锁屏功能已启用", 3000)
        else:
            # 禁用防锁屏
            screen_keeper.stop_keep_alive()
            self.log_text.append("[系统] 已禁用防锁屏功能")
            self.statusBar().showMessage("防锁屏功能已禁用", 3000)
    
    def toggle_server(self):
        if not self.server_running:
            self.start_server()
        else:
            self.stop_server()
            
    def start_server(self):
        if self.steps_table.rowCount() == 0:
            QMessageBox.warning(self, "警告", 
                               "请在启动服务前配置自动化步骤！")
            return
            
        # 保存当前配置到临时文件，供服务读取
        current_config_file = "current_automation_config.json"
        try:
            steps = []
            for row in range(self.steps_table.rowCount()):
                step = {
                    'type': self.steps_table.item(row, 1).text(),
                    'action': self.steps_table.item(row, 2).text(),
                    'interval': self.steps_table.item(row, 3).text()
                }
                steps.append(step)
                
            config = {
                'version': '1.0',
                'created': datetime.now().isoformat(),
                'source_file': self.config_file if self.config_file else 'unsaved',
                'steps': steps
            }
            
            with open(current_config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
                
            self.log(f"已保存当前配置到: {current_config_file}")
            
        except Exception as e:
            error_msg = f"保存当前配置失败: {str(e)}"
            self.log(error_msg)
            QMessageBox.critical(self, "错误", error_msg)
            return
        
        try:
            self.log("正在启动服务...")
            self.start_server_btn.setEnabled(False)  # 禁用按钮防止重复点击
            QApplication.processEvents()  # 更新UI
            
            # 直接调用server_runner模块的启动函数
            if server_runner.start_api_server():
                self.server_running = True
                self.server_status_label.setText("● 服务状态：在线 (端口 9897)")
                self.start_server_btn.setText("停止服务")
                self.log("✓ 服务已成功启动在端口 9897")
                self.log("配置文件已重新加载")
            else:
                # 获取详细错误信息
                error_msg = server_runner.get_server_error() if hasattr(server_runner, 'get_server_error') else "未知错误"
                self.log(f"✗ 服务启动失败: {error_msg}")
                self.server_running = False
                
                # 显示详细错误对话框
                QMessageBox.critical(self, "服务启动失败", 
                                   f"无法启动API服务：\n\n{error_msg}\n\n"
                                   "可能的解决方案：\n"
                                   "1. 检查端口9897是否被占用\n"
                                   "2. 以管理员权限运行程序\n"
                                   "3. 检查防火墙设置")
                
        except ImportError as e:
            error_msg = f"导入server_runner模块失败: {str(e)}"
            self.log(error_msg)
            QMessageBox.critical(self, "模块错误", 
                               f"{error_msg}\n\n"
                               "这通常是打包问题，请确保：\n"
                               "1. server_runner.py文件存在\n"
                               "2. 使用正确的打包命令")
            self.server_running = False
        except Exception as e:
            error_msg = f"启动服务时出错: {str(e)}"
            self.log(error_msg)
            QMessageBox.critical(self, "错误", error_msg)
            self.server_running = False
        finally:
            self.start_server_btn.setEnabled(True)  # 重新启用按钮
        
    def stop_server(self):
        """停止服务"""
        try:
            # 直接调用server_runner模块的停止函数
            server_runner.stop_api_server()
            self.server_running = False
            self.server_status_label.setText("● 服务状态：离线")
            self.start_server_btn.setText("启动服务")
            self.log("服务已停止")
            
        except Exception as e:
            self.log(f"停止服务时出错: {str(e)}")
            self.server_running = False
            self.server_status_label.setText("● 服务状态：离线")
            self.start_server_btn.setText("启动服务")
        
    def update_current_config(self):
        """更新当前配置文件（服务运行时）"""
        if not self.server_running:
            return
            
        current_config_file = "current_automation_config.json"
        try:
            steps = []
            for row in range(self.steps_table.rowCount()):
                step = {
                    'type': self.steps_table.item(row, 1).text(),
                    'action': self.steps_table.item(row, 2).text(),
                    'interval': self.steps_table.item(row, 3).text()
                }
                steps.append(step)
                
            config = {
                'version': '1.0',
                'created': datetime.now().isoformat(),
                'source_file': self.config_file if self.config_file else 'unsaved',
                'steps': steps
            }
            
            with open(current_config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
                
            self.log("已更新服务配置")
            
        except Exception as e:
            self.log(f"更新服务配置失败: {str(e)}")
    
    def log(self, message):
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.append(f"[{timestamp}] {message}")
        self.statusBar().showMessage(message, 3000)
    
    def closeEvent(self, event):
        """窗口关闭时停止服务和防锁屏"""
        # 停止防锁屏功能
        if self.prevent_lock_checkbox.isChecked():
            screen_keeper.stop_keep_alive()
        
        if self.server_running:
            reply = QMessageBox.question(self, '退出',
                                        '服务正在运行，确定要退出吗？',
                                        QMessageBox.Yes | QMessageBox.No)
            if reply == QMessageBox.Yes:
                self.stop_server()
                event.accept()
            else:
                event.ignore()
        else:
            event.accept()

# API服务代码已移至server_runner.py
# 通过导入server_runner模块直接调用服务函数

def main():
    app_qt = QApplication(sys.argv)
    app_qt.setStyle('Fusion')
    
    window = AutomationService()
    window.show()
    
    sys.exit(app_qt.exec_())

if __name__ == "__main__":
    main()