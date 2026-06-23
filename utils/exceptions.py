# -*- coding:UTF-8 -*-
"""
统一异常处理模块
定义框架中使用的所有异常类型
"""


class APIException(Exception):
    """API异常基类"""
    
    def __init__(self, message: str, api_name: str = None, details: dict = None):
        """
        初始化异常
        
        Args:
            message: 异常消息
            api_name: API名称
            details: 详细信息字典
        """
        self.message = message
        self.api_name = api_name
        self.details = details or {}
        super().__init__(self.format_message())
    
    def format_message(self) -> str:
        """格式化异常消息"""
        msg = f"❌ {self.message}"
        if self.api_name:
            msg = f"[{self.api_name}] {msg}"
        if self.details:
            msg += f"\n详细信息: {self.details}"
        return msg


class APIRequestException(APIException):
    """API请求异常（网络、连接等问题）"""
    pass


class APIResponseException(APIException):
    """API响应异常（状态码、响应格式等问题）"""
    
    def __init__(self, message: str, api_name: str = None, 
                 status_code: int = None, response_body: str = None):
        """
        初始化响应异常
        
        Args:
            message: 异常消息
            api_name: API名称
            status_code: HTTP状态码
            response_body: 响应体内容
        """
        details = {}
        if status_code:
            details['status_code'] = status_code
        if response_body:
            details['response_body'] = response_body[:500]  # 限制长度
        super().__init__(message, api_name, details)
        self.status_code = status_code
        self.response_body = response_body


class APIAssertionException(APIException):
    """API断言异常（断言失败）"""
    
    def __init__(self, message: str, api_name: str = None,
                 expected: any = None, actual: any = None):
        """
        初始化断言异常
        
        Args:
            message: 异常消息
            api_name: API名称
            expected: 期望值
            actual: 实际值
        """
        details = {}
        if expected is not None:
            details['expected'] = expected
        if actual is not None:
            details['actual'] = actual
        super().__init__(message, api_name, details)
        self.expected = expected
        self.actual = actual


class APITimeoutException(APIRequestException):
    """API超时异常"""
    
    def __init__(self, api_name: str = None, timeout: int = None):
        """
        初始化超时异常
        
        Args:
            api_name: API名称
            timeout: 超时时间（秒）
        """
        message = f"请求超时"
        if timeout:
            message += f" (>{timeout}秒)"
        super().__init__(message, api_name)
        self.timeout = timeout


class APIConnectionException(APIRequestException):
    """API连接异常"""
    
    def __init__(self, api_name: str = None, url: str = None, error: str = None):
        """
        初始化连接异常
        
        Args:
            api_name: API名称
            url: 请求URL
            error: 错误信息
        """
        message = "连接失败"
        details = {}
        if url:
            details['url'] = url
        if error:
            details['error'] = error
        super().__init__(message, api_name, details)
        self.url = url


class APIConfigException(APIException):
    """API配置异常（配置错误、缺失等）"""
    
    def __init__(self, message: str, config_key: str = None):
        """
        初始化配置异常
        
        Args:
            message: 异常消息
            config_key: 配置键名
        """
        details = {}
        if config_key:
            details['config_key'] = config_key
        super().__init__(message, None, details)
        self.config_key = config_key


class TokenException(APIException):
    """Token相关异常"""
    
    def __init__(self, message: str, details: dict = None):
        """
        初始化Token异常
        
        Args:
            message: 异常消息
            details: 详细信息
        """
        super().__init__(message, "TokenManager", details)


# 异常映射表：将requests异常映射到框架异常
EXCEPTION_MAPPING = {
    'Timeout': APITimeoutException,
    'ConnectionError': APIConnectionException,
    'HTTPError': APIResponseException,
    'RequestException': APIRequestException,
}


def map_requests_exception(exc: Exception, api_name: str = None) -> APIException:
    """
    将requests异常映射为框架异常
    
    Args:
        exc: requests异常
        api_name: API名称
    
    Returns:
        框架异常实例
    """
    import requests
    
    exc_name = exc.__class__.__name__
    
    if isinstance(exc, requests.Timeout):
        return APITimeoutException(api_name=api_name)
    
    elif isinstance(exc, requests.ConnectionError):
        return APIConnectionException(
            api_name=api_name,
            error=str(exc)
        )
    
    elif isinstance(exc, requests.HTTPError):
        response = getattr(exc, 'response', None)
        return APIResponseException(
            message="HTTP错误",
            api_name=api_name,
            status_code=response.status_code if response else None,
            response_body=response.text if response else None
        )
    
    elif isinstance(exc, requests.RequestException):
        return APIRequestException(
            message=f"请求异常: {str(exc)}",
            api_name=api_name
        )
    
    else:
        # 未知异常，包装为APIException
        return APIException(
            message=f"未知错误: {str(exc)}",
            api_name=api_name
        )
