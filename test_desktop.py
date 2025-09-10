"""
测试切换到桌面的功能
"""
import win32com.client
import time
import pyautogui

def test_shell_desktop():
    """使用Windows Shell COM对象切换到桌面"""
    print("测试方法1: 使用Windows Shell COM对象")
    try:
        shell = win32com.client.Dispatch("Shell.Application")
        print("创建Shell对象成功")
        
        # 调用显示桌面方法
        shell.ToggleDesktop()
        print("第一次ToggleDesktop调用完成")
        time.sleep(0.5)
        
        # 确保在桌面（连续调用奇数次会显示桌面）
        shell.ToggleDesktop()
        shell.ToggleDesktop()
        print("确保在桌面的调用完成")
        
        print("✓ Shell方法成功")
        return True
    except Exception as e:
        print(f"✗ Shell方法失败: {e}")
        return False

def test_pyautogui_desktop():
    """使用pyautogui快捷键切换到桌面"""
    print("\n测试方法2: 使用pyautogui快捷键")
    try:
        # 方法1: Win+D
        print("尝试 Win+D...")
        pyautogui.hotkey('win', 'd')
        time.sleep(1)
        print("✓ Win+D 执行完成")
        
        # 方法2: Win+M
        print("尝试 Win+M...")
        pyautogui.hotkey('win', 'm')
        time.sleep(1)
        print("✓ Win+M 执行完成")
        
        return True
    except Exception as e:
        print(f"✗ pyautogui方法失败: {e}")
        return False

def test_alternative_method():
    """使用其他方法显示桌面"""
    print("\n测试方法3: 使用Shell.MinimizeAll")
    try:
        shell = win32com.client.Dispatch("Shell.Application")
        # 最小化所有窗口
        shell.MinimizeAll()
        print("✓ MinimizeAll 执行完成")
        return True
    except Exception as e:
        print(f"✗ MinimizeAll失败: {e}")
        return False

if __name__ == "__main__":
    print("=" * 50)
    print("开始测试切换到桌面功能")
    print("=" * 50)
    
    print("\n3秒后开始测试，请观察屏幕变化...")
    time.sleep(3)
    
    # 测试各种方法
    test_shell_desktop()
    time.sleep(2)
    
    test_pyautogui_desktop()
    time.sleep(2)
    
    test_alternative_method()
    
    print("\n" + "=" * 50)
    print("测试完成！")
    print("如果能看到桌面，说明至少有一种方法有效")
    print("=" * 50)