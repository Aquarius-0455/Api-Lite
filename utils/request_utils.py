# -*- coding:UTF-8 -*-
"""
HTTP请求工具类
优化内容：
1. 单例模式Session管理
2. 智能重试机制（指数退避）
3. 详细的请求/响应日志
4. 可配置的超时和重试策略
"""
import json
import time
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from utils.logger import logger


class RequestUtils:
    """HTTP请求工具类（单例模式 + 智能重试）"""
    _instance = None
    _session = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._session = cls._create_session()
        return cls._instance
    
    @classmethod
    def _create_session(cls, 
                       max_retries: int = 3,
                       backoff_factor: float = 0.5,
                       status_forcelist: tuple = (500, 502, 503, 504, 429)):
        """
        创建带重试机制的Session
        
        Args:
            max_retries: 最大重试次数（默认3次）
            backoff_factor: 退避因子（默认0.5秒）
                重试等待时间 = {backoff_factor} * (2 ** (重试次数 - 1))
                第1次重试: 0.5秒
                第2次重试: 1秒
                第3次重试: 2秒
            status_forcelist: 需要重试的HTTP状态码
                500: Internal Server Error
                502: Bad Gateway
                503: Service Unavailable
                504: Gateway Timeout
                429: Too Many Requests
        
        Returns:
            配置好的Session对象
        """
        session = requests.Session()
        
        # 配置重试策略
        retry_strategy = Retry(
            total=max_retries,                    # 总重试次数
            backoff_factor=backoff_factor,        # 指数退避因子
            status_forcelist=status_forcelist,    # 需要重试的状态码
            allowed_methods=["GET", "POST", "PUT", "DELETE", "PATCH"],  # 允许重试的方法
            raise_on_status=False                 # 不自动抛出异常
        )
        
        # 创建HTTP适配器
        adapter = HTTPAdapter(
            max_retries=retry_strategy,
            pool_connections=10,      # 连接池大小
            pool_maxsize=10           # 最大连接数
        )
        
        # 挂载适配器到Session
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        
        logger.info(f"🔧 HTTP Session已初始化 [重试次数:{max_retries}, 退避因子:{backoff_factor}s]")
        
        return session
    
    def send_request(self, timeout: int = 30, **kwargs):
        """
        发送HTTP请求（带重试机制）
        
        Args:
            timeout: 请求超时时间（秒），默认30秒
            **kwargs: requests.request的参数
        
        Returns:
            Response对象
        """
        # 设置默认超时
        if 'timeout' not in kwargs:
            kwargs['timeout'] = timeout
        
        # 记录请求开始时间
        start_time = time.time()
        
        # 日志记录
        logger.info(f"{'='*80}")
        logger.info(f"📤 请求 {kwargs['method']} {kwargs['url']}")
        
        if kwargs.get("headers"):
            logger.info(f"📋 Headers: {json.dumps(kwargs['headers'], indent=2, ensure_ascii=False)}")
        
        if kwargs.get("params"):
            logger.info(f"🔗 Params: {json.dumps(kwargs['params'], indent=2, ensure_ascii=False)}")
        
        if kwargs.get("data"):
            logger.info(f"📦 Data: {json.dumps(kwargs['data'], indent=2, ensure_ascii=False)}")
        
        if kwargs.get("json"):
            logger.info(f"📦 JSON: {json.dumps(kwargs['json'], indent=2, ensure_ascii=False)}")
        
        # 发送请求
        try:
            response = self._session.request(**kwargs, verify=False)
            
            # 计算耗时
            elapsed = (time.time() - start_time) * 1000  # 转换为毫秒
            
            # 记录响应
            try:
                response_json = response.json()
                logger.info(f"📥 响应[{response.status_code}] 耗时:{elapsed:.0f}ms")
                logger.info(f"   {json.dumps(response_json, indent=2, ensure_ascii=False)}")
            except:
                logger.info(f"📥 响应[{response.status_code}] 耗时:{elapsed:.0f}ms")
                logger.info(f"   {response.text[:500]}")
            
            # 检查是否有重试
            if hasattr(response.raw, 'retries') and response.raw.retries:
                retry_count = response.raw.retries.history
                if retry_count:
                    logger.warning(f"🔄 请求经过 {len(retry_count)} 次重试")
            
            logger.info(f"{'='*80}\n")
            return response
            
        except requests.exceptions.Timeout:
            logger.error(f"❌ 请求超时 (>{timeout}s)")
            logger.info(f"{'='*80}\n")
            raise
        
        except requests.exceptions.ConnectionError as e:
            logger.error(f"❌ 连接错误: {e}")
            logger.info(f"{'='*80}\n")
            raise
        
        except requests.exceptions.RequestException as e:
            logger.error(f"❌ 请求失败: {e}")
            logger.info(f"{'='*80}\n")
            raise
        
        except Exception as e:
            logger.error(f"❌ 未知错误: {e}")
            logger.info(f"{'='*80}\n")
            raise
    
    def get_session_info(self):
        """获取Session配置信息"""
        adapters = self._session.adapters
        info = {
            "adapters": len(adapters),
            "retry_config": {}
        }
        
        for prefix, adapter in adapters.items():
            if hasattr(adapter, 'max_retries'):
                retry = adapter.max_retries
                info["retry_config"][prefix] = {
                    "total": retry.total,
                    "backoff_factor": retry.backoff_factor,
                    "status_forcelist": list(retry.status_forcelist) if retry.status_forcelist else []
                }
        
        return info
    
    def print_session_info(self):
        """打印Session配置信息"""
        info = self.get_session_info()
        logger.info("=" * 50)
        logger.info("📊 HTTP Session配置信息")
        logger.info("=" * 50)
        for prefix, config in info["retry_config"].items():
            logger.info(f"  {prefix}")
            logger.info(f"    最大重试次数: {config['total']}")
            logger.info(f"    退避因子: {config['backoff_factor']}s")
            logger.info(f"    重试状态码: {config['status_forcelist']}")
        logger.info("=" * 50)

