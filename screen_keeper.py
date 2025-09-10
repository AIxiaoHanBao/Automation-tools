"""
屏幕保持活跃模块
防止系统锁屏或进入睡眠状态
"""

import ctypes
import threading
import time
import pyautogui
from ctypes import wintypes

# Windows API 常量
ES_CONTINUOUS = 0x80000000
ES_SYSTEM_REQUIRED = 0x00000001
ES_DISPLAY_REQUIRED = 0x00000002
ES_AWAYMODE_REQUIRED = 0x00000040

class ScreenKeeper:
    """防止系统锁屏的管理类"""
    
    def __init__(self):
        self.keep_alive_thread = None
        self.stop_flag = threading.Event()
        self.is_running = False
        self.method = "api"  # 默认使用API方法
        
    def start_keep_alive(self, method="api", interval=50):
        """
        启动防锁屏功能
        
        Args:
            method: 防锁屏方法
                   - "api": 使用Windows API（推荐）
                   - "mouse": 模拟鼠标微移动
                   - "key": 模拟按键（F15）
            interval: 执行间隔（秒）
        """
        if self.is_running:
            return True
            
        self.method = method
        self.stop_flag.clear()
        self.is_running = True
        
        if method == "api":
            # 使用Windows API方法，设置一次即可
            self._set_thread_execution_state(True)
            print("[ScreenKeeper] 已启用Windows API防锁屏")
        else:
            # 使用模拟输入方法，需要持续运行
            self.keep_alive_thread = threading.Thread(
                target=self._keep_alive_worker,
                args=(method, interval),
                daemon=True
            )
            self.keep_alive_thread.start()
            print(f"[ScreenKeeper] 已启动{method}模式防锁屏，间隔{interval}秒")
            
        return True
        
    def stop_keep_alive(self):
        """停止防锁屏功能"""
        if not self.is_running:
            return
            
        self.stop_flag.set()
        self.is_running = False
        
        if self.method == "api":
            self._set_thread_execution_state(False)
            print("[ScreenKeeper] 已停用Windows API防锁屏")
        else:
            if self.keep_alive_thread and self.keep_alive_thread.is_alive():
                self.keep_alive_thread.join(timeout=2)
                print("[ScreenKeeper] 已停止防锁屏")
                
    def _keep_alive_worker(self, method, interval):
        """防锁屏工作线程"""
        while not self.stop_flag.is_set():
            try:
                if method == "mouse":
                    self._simulate_mouse_move()
                elif method == "key":
                    self._simulate_key_press()
                    
                # 等待指定间隔
                self.stop_flag.wait(interval)
                
            except Exception as e:
                print(f"[ScreenKeeper] 防锁屏执行出错: {e}")
                time.sleep(5)
                
    def _simulate_mouse_move(self):
        """模拟鼠标微移动"""
        try:
            current_x, current_y = pyautogui.position()
            # 微移动1像素再移回来
            pyautogui.moveTo(current_x + 1, current_y, duration=0.01)
            pyautogui.moveTo(current_x, current_y, duration=0.01)
        except:
            pass
            
    def _simulate_key_press(self):
        """模拟按键（F15不会触发任何功能）"""
        try:
            pyautogui.press('f15')
        except:
            # 如果F15不可用，使用Shift键
            try:
                pyautogui.press('shift')
            except:
                pass
                
    def _set_thread_execution_state(self, keep_alive=True):
        """
        使用Windows API设置线程执行状态
        这是最可靠的防锁屏方法
        """
        try:
            if keep_alive:
                # 阻止系统进入睡眠状态和关闭显示器
                ctypes.windll.kernel32.SetThreadExecutionState(
                    ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED
                )
            else:
                # 恢复默认状态
                ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS)
            return True
        except Exception as e:
            print(f"[ScreenKeeper] 设置线程执行状态失败: {e}")
            return False
            
    def is_workstation_locked(self):
        """检测Windows是否已锁屏"""
        try:
            # 方法1：检查前台窗口
            user32 = ctypes.windll.User32
            hwnd = user32.GetForegroundWindow()
            
            # 如果没有前台窗口，可能已锁屏
            if hwnd == 0:
                return True
                
            # 方法2：尝试获取桌面窗口
            desktop = user32.GetDesktopWindow()
            if desktop == 0:
                return True
                
            return False
        except:
            return False
            
    def prevent_lock_with_activity(self):
        """
        通过模拟用户活动来防止锁屏
        这个方法会重置空闲计时器
        """
        try:
            # 发送空输入来重置空闲计时器
            ctypes.windll.user32.SendInput(0, None, 0)
            return True
        except:
            return False


class AutoUnlocker:
    """
    自动解锁功能（需要谨慎使用）
    警告：存储密码会带来安全风险
    """
    
    def __init__(self):
        self.password = None
        self.enabled = False
        
    def set_password(self, password):
        """
        设置解锁密码
        警告：密码将以明文形式存储在内存中
        """
        self.password = password
        self.enabled = True
        print("[AutoUnlocker] 已设置自动解锁密码（请注意安全风险）")
        
    def try_unlock(self):
        """
        尝试自动解锁
        返回：是否成功解锁
        """
        if not self.enabled or not self.password:
            return False
            
        try:
            # 检测是否锁屏
            keeper = ScreenKeeper()
            if not keeper.is_workstation_locked():
                return True  # 未锁屏，无需解锁
                
            print("[AutoUnlocker] 检测到锁屏，尝试自动解锁...")
            
            # 模拟按键唤醒屏幕
            pyautogui.press('space')
            time.sleep(1)
            
            # 输入密码
            pyautogui.write(self.password)
            time.sleep(0.5)
            
            # 按回车确认
            pyautogui.press('enter')
            time.sleep(2)
            
            # 检查是否解锁成功
            if not keeper.is_workstation_locked():
                print("[AutoUnlocker] 解锁成功")
                return True
            else:
                print("[AutoUnlocker] 解锁失败")
                return False
                
        except Exception as e:
            print(f"[AutoUnlocker] 解锁过程出错: {e}")
            return False
            
    def disable(self):
        """禁用自动解锁并清除密码"""
        self.password = None
        self.enabled = False
        print("[AutoUnlocker] 已禁用自动解锁")


# 全局实例
screen_keeper = ScreenKeeper()
auto_unlocker = AutoUnlocker()


# 便捷函数
def start_prevent_lock(method="api", interval=50):
    """启动防锁屏"""
    return screen_keeper.start_keep_alive(method, interval)
    
def stop_prevent_lock():
    """停止防锁屏"""
    screen_keeper.stop_keep_alive()
    
def is_locked():
    """检查是否锁屏"""
    return screen_keeper.is_workstation_locked()
    
def enable_auto_unlock(password):
    """启用自动解锁（需要密码）"""
    auto_unlocker.set_password(password)
    
def disable_auto_unlock():
    """禁用自动解锁"""
    auto_unlocker.disable()


if __name__ == "__main__":
    # 测试代码
    print("测试防锁屏功能...")
    
    # 测试API方法
    print("\n1. 测试Windows API方法：")
    start_prevent_lock("api")
    time.sleep(5)
    stop_prevent_lock()
    
    # 测试鼠标移动方法
    print("\n2. 测试鼠标移动方法：")
    start_prevent_lock("mouse", interval=2)
    time.sleep(10)
    stop_prevent_lock()
    
    # 测试锁屏检测
    print("\n3. 测试锁屏检测：")
    print(f"当前是否锁屏: {is_locked()}")
    
    print("\n测试完成！")