"""
日志管理模块
- 记录自动化执行日志
- 最新消息在最上面
- 日志文件最大500MB
- 超过限制时删除旧记录
"""

import os
import json
import time
from datetime import datetime
from typing import List, Dict, Any
import threading

class LogManager:
    def __init__(self, log_file: str = "automation_logs.json", max_size_mb: float = 500):
        """
        初始化日志管理器
        
        Args:
            log_file: 日志文件路径
            max_size_mb: 最大文件大小（MB）
        """
        self.log_file = log_file
        self.max_size_bytes = max_size_mb * 1024 * 1024  # 转换为字节
        self.lock = threading.Lock()
        self._ensure_log_file()
    
    def _ensure_log_file(self):
        """确保日志文件存在"""
        if not os.path.exists(self.log_file):
            with open(self.log_file, 'w', encoding='utf-8') as f:
                json.dump([], f, ensure_ascii=False)
    
    def _get_file_size(self) -> int:
        """获取日志文件大小（字节）"""
        if os.path.exists(self.log_file):
            return os.path.getsize(self.log_file)
        return 0
    
    def _load_logs(self) -> List[Dict[str, Any]]:
        """加载日志记录"""
        try:
            with open(self.log_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            return []
    
    def _save_logs(self, logs: List[Dict[str, Any]]):
        """保存日志记录"""
        with open(self.log_file, 'w', encoding='utf-8') as f:
            json.dump(logs, f, ensure_ascii=False, indent=2)
    
    def _trim_logs_if_needed(self, logs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        如果文件即将超过限制，删除最旧的记录
        
        Args:
            logs: 日志列表
            
        Returns:
            修剪后的日志列表
        """
        # 先保存到临时文件检查大小
        temp_file = self.log_file + '.tmp'
        with open(temp_file, 'w', encoding='utf-8') as f:
            json.dump(logs, f, ensure_ascii=False, indent=2)
        
        file_size = os.path.getsize(temp_file)
        
        # 如果超过90%的限制，开始删除旧记录
        threshold = self.max_size_bytes * 0.9
        
        if file_size > threshold:
            # 删除最后20%的记录（最旧的）
            delete_count = max(1000, len(logs) // 5)  # 至少删除1000条或20%
            logs = logs[:-delete_count] if len(logs) > delete_count else logs[:100]  # 保留至少100条最新的
            
            # 添加一条系统消息说明日志被清理
            logs.insert(0, {
                "timestamp": datetime.now().isoformat(),
                "type": "SYSTEM",
                "message": f"日志文件接近500MB限制，已删除{delete_count}条旧记录",
                "source": "LogManager"
            })
        
        # 删除临时文件
        try:
            os.remove(temp_file)
        except:
            pass
        
        return logs
    
    def add_log(self, log_type: str, message: str, source: str, details: Dict[str, Any] = None):
        """
        添加日志记录（最新的在最前面）
        
        Args:
            log_type: 日志类型 (TEST_RUN, API_CALL, ERROR, INFO等)
            message: 日志消息
            source: 日志来源 (GUI, API等)
            details: 额外的详细信息
        """
        with self.lock:
            logs = self._load_logs()
            
            # 创建新日志条目
            log_entry = {
                "timestamp": datetime.now().isoformat(),
                "type": log_type,
                "message": message,
                "source": source,
                "details": details or {}
            }
            
            # 新日志插入到最前面
            logs.insert(0, log_entry)
            
            # 检查并修剪日志
            logs = self._trim_logs_if_needed(logs)
            
            # 保存日志
            self._save_logs(logs)
    
    def add_test_run_log(self, steps: List[Dict], results: List[str] = None):
        """
        添加测试运行日志
        
        Args:
            steps: 执行的步骤列表
            results: 执行结果
        """
        details = {
            "steps_count": len(steps),
            "steps": steps,
            "results": results or [],
            "execution_time": datetime.now().isoformat()
        }
        
        self.add_log(
            log_type="TEST_RUN",
            message=f"执行测试运行，包含{len(steps)}个步骤",
            source="GUI",
            details=details
        )
    
    def add_api_call_log(self, endpoint: str, config_file: str = None, 
                         steps_count: int = 0, results: List[str] = None,
                         request_data: Dict = None):
        """
        添加API调用日志
        
        Args:
            endpoint: API端点
            config_file: 配置文件路径
            steps_count: 步骤数量
            results: 执行结果
            request_data: 请求数据
        """
        details = {
            "endpoint": endpoint,
            "config_file": config_file,
            "steps_count": steps_count,
            "results": results or [],
            "request_data": request_data or {},
            "execution_time": datetime.now().isoformat()
        }
        
        self.add_log(
            log_type="API_CALL",
            message=f"API调用: {endpoint}",
            source="API",
            details=details
        )
    
    def get_recent_logs(self, count: int = 100) -> List[Dict[str, Any]]:
        """
        获取最近的日志记录
        
        Args:
            count: 获取的日志数量
            
        Returns:
            日志列表
        """
        with self.lock:
            logs = self._load_logs()
            return logs[:count]
    
    def get_logs_by_type(self, log_type: str, count: int = 100) -> List[Dict[str, Any]]:
        """
        根据类型获取日志
        
        Args:
            log_type: 日志类型
            count: 获取的日志数量
            
        Returns:
            日志列表
        """
        with self.lock:
            logs = self._load_logs()
            filtered_logs = [log for log in logs if log.get('type') == log_type]
            return filtered_logs[:count]
    
    def clear_old_logs(self, days: int = 30):
        """
        清理指定天数之前的日志
        
        Args:
            days: 保留最近多少天的日志
        """
        from datetime import datetime, timedelta
        
        with self.lock:
            logs = self._load_logs()
            cutoff_date = datetime.now() - timedelta(days=days)
            
            # 过滤出需要保留的日志
            kept_logs = []
            for log in logs:
                try:
                    log_date = datetime.fromisoformat(log['timestamp'])
                    if log_date > cutoff_date:
                        kept_logs.append(log)
                except:
                    # 如果时间戳解析失败，保留该日志
                    kept_logs.append(log)
            
            # 添加清理记录
            if len(logs) > len(kept_logs):
                kept_logs.insert(0, {
                    "timestamp": datetime.now().isoformat(),
                    "type": "SYSTEM",
                    "message": f"清理了{len(logs) - len(kept_logs)}条超过{days}天的旧日志",
                    "source": "LogManager"
                })
            
            self._save_logs(kept_logs)
    
    def get_log_stats(self) -> Dict[str, Any]:
        """
        获取日志统计信息
        
        Returns:
            统计信息字典
        """
        with self.lock:
            logs = self._load_logs()
            file_size = self._get_file_size()
            
            # 统计各类型日志数量
            type_counts = {}
            for log in logs:
                log_type = log.get('type', 'UNKNOWN')
                type_counts[log_type] = type_counts.get(log_type, 0) + 1
            
            return {
                "total_logs": len(logs),
                "file_size_mb": round(file_size / (1024 * 1024), 2),
                "max_size_mb": self.max_size_bytes / (1024 * 1024),
                "usage_percent": round((file_size / self.max_size_bytes) * 100, 2),
                "type_counts": type_counts,
                "oldest_log": logs[-1]['timestamp'] if logs else None,
                "newest_log": logs[0]['timestamp'] if logs else None
            }

# 创建全局日志管理器实例
log_manager = LogManager()