# -*- coding:UTF-8 -*-
"""
增强版日志管理器
优化内容：
1. 支持控制台和文件双输出
2. 文件大小和时间双重轮转机制
3. 可配置的日志级别
4. 彩色控制台输出（可选）
"""
import os
import logging
import logging.handlers


class Logger:
    """单例日志类"""
    _instance = None
    _logger = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self, log_level=logging.INFO, enable_console=True):
        """
        初始化日志器
        
        Args:
            log_level: 日志级别 (DEBUG, INFO, WARNING, ERROR, CRITICAL)
            enable_console: 是否启用控制台输出
        """
        if self._logger is None:
            self._logger = logging.getLogger('DI_Api')
            # 从环境变量读取日志级别，默认为INFO
            env_level = os.getenv('LOG_LEVEL', 'INFO').upper()
            level_map = {
                'DEBUG': logging.DEBUG,
                'INFO': logging.INFO,
                'WARNING': logging.WARNING,
                'ERROR': logging.ERROR,
                'CRITICAL': logging.CRITICAL
            }
            self._logger.setLevel(level_map.get(env_level, log_level))
            
            # 防止日志重复
            self._logger.handlers.clear()
            
            # 日志格式
            detailed_fmt = "%(asctime)s [%(levelname)-8s] [%(name)s] [%(filename)s:%(lineno)d] - %(message)s"
            simple_fmt = "%(asctime)s [%(levelname)-8s] - %(message)s"
            
            detailed_formatter = logging.Formatter(detailed_fmt, datefmt='%Y-%m-%d %H:%M:%S')
            simple_formatter = logging.Formatter(simple_fmt, datefmt='%Y-%m-%d %H:%M:%S')
            
            project_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            log_dir = os.path.join(project_path, 'log')
            
            # 确保日志目录存在
            os.makedirs(log_dir, exist_ok=True)
            
            # ========== 文件处理器1: 按时间轮转 ==========
            log_file = os.path.join(log_dir, 'requests.log')
            time_handler = logging.handlers.TimedRotatingFileHandler(
                filename=log_file,
                when='midnight',      # 每天午夜轮转
                interval=1,           # 间隔1天
                backupCount=7,        # 保留7天
                encoding='utf-8'
            )
            
            # 自定义日志文件命名
            def namer(filename):
                dir_name, base_name = os.path.split(filename)
                base_name = base_name.replace('requests.log.', 'requests_')
                return os.path.join(dir_name, base_name)
            
            time_handler.namer = namer
            time_handler.suffix = "_%Y-%m-%d.log"
            time_handler.setFormatter(detailed_formatter)
            time_handler.setLevel(logging.DEBUG)
            self._logger.addHandler(time_handler)
            
            # ========== 文件处理器2: 按大小轮转（防止单个文件过大）==========
            size_log_file = os.path.join(log_dir, 'requests_size.log')
            size_handler = logging.handlers.RotatingFileHandler(
                filename=size_log_file,
                maxBytes=10 * 1024 * 1024,  # 10MB
                backupCount=5,               # 保留5个备份
                encoding='utf-8'
            )
            size_handler.setFormatter(detailed_formatter)
            size_handler.setLevel(logging.DEBUG)
            self._logger.addHandler(size_handler)
            
            # ========== 控制台处理器 ==========
            if enable_console:
                console_handler = logging.StreamHandler()
                console_handler.setFormatter(simple_formatter)
                # 控制台只显示INFO及以上级别
                console_handler.setLevel(logging.INFO)
                self._logger.addHandler(console_handler)
            
            # ========== 错误日志单独记录 ==========
            error_log_file = os.path.join(log_dir, 'error.log')
            error_handler = logging.handlers.RotatingFileHandler(
                filename=error_log_file,
                maxBytes=5 * 1024 * 1024,   # 5MB
                backupCount=3,
                encoding='utf-8'
            )
            error_handler.setFormatter(detailed_formatter)
            error_handler.setLevel(logging.ERROR)  # 只记录ERROR及以上
            self._logger.addHandler(error_handler)
    
    def get_logger(self):
        """获取日志器实例"""
        return self._logger
    
    def set_level(self, level):
        """
        动态设置日志级别
        
        Args:
            level: 日志级别 (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        """
        if isinstance(level, str):
            level = getattr(logging, level.upper(), logging.INFO)
        self._logger.setLevel(level)


# 全局日志实例
logger = Logger().get_logger()


# 便捷函数
def set_log_level(level):
    """设置日志级别"""
    Logger().set_level(level)


def get_logger():
    """获取日志器"""
    return logger
