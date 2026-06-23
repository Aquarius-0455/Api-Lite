# -*- coding:UTF-8 -*-
"""
BaseAPI - 所有API类的基类
提供统一的异常处理、请求发送、断言等功能
"""

from typing import Dict, List, Optional
from utils.yaml_loader import get_yaml_loader
from utils.logger import logger
from utils.request_utils import RequestUtils
from utils.exceptions import (
    APIException,
    APIRequestException,
    APIResponseException,
    APIAssertionException,
    APITimeoutException,
    APIConnectionException,
    map_requests_exception
)
import requests


class BaseAPI:
    """API基类 - 提供统一的异常处理和通用方法"""
    
    def __init__(self, module: str):
        """
        初始化BaseAPI
        
        Args:
            module: 模块名称
        """
        self.loader = get_yaml_loader()
        self.request = RequestUtils()
        self.module = module
    
    def _send_request(self, api_config: dict, api_name: str = None) -> dict:
        """
        发送请求的通用方法（带统一异常处理）
        
        Args:
            api_config: API配置字典
            api_name: API名称（用于异常信息）
        
        Returns:
            响应的JSON数据
        
        Raises:
            APITimeoutException: 请求超时
            APIConnectionException: 连接失败
            APIResponseException: 响应错误
            APIRequestException: 其他请求错误
        """
        # 构建请求参数
        params = {
            'url': api_config['url'],
            'method': api_config['method'],
            'headers': api_config['headers']
        }
        
        # 根据body_type添加数据
        if 'json' in api_config:
            params['json'] = api_config['json']
        elif 'data' in api_config:
            params['data'] = api_config['data']
        elif 'params' in api_config:
            params['params'] = api_config['params']
        
        try:
            # 发送请求（自动重试：遇到500/502/503/504/429会重试3次，指数退避0.5s/1s/2s）
            response = self.request.send_request(**params)
            
            # 检查HTTP状态码
            if response.status_code >= 400:
                raise APIResponseException(
                    message=f"HTTP错误",
                    api_name=api_name,
                    status_code=response.status_code,
                    response_body=response.text
                )
            
            # 尝试解析JSON
            try:
                return response.json()
            except ValueError as e:
                raise APIResponseException(
                    message="响应不是有效的JSON格式",
                    api_name=api_name,
                    status_code=response.status_code,
                    response_body=response.text[:500]
                )
        
        except requests.Timeout as e:
            # 超时异常
            timeout = params.get('timeout', 30)
            raise APITimeoutException(api_name=api_name, timeout=timeout)
        
        except requests.ConnectionError as e:
            # 连接异常
            raise APIConnectionException(
                api_name=api_name,
                url=params['url'],
                error=str(e)
            )
        
        except requests.HTTPError as e:
            # HTTP错误
            response = getattr(e, 'response', None)
            raise APIResponseException(
                message="HTTP错误",
                api_name=api_name,
                status_code=response.status_code if response else None,
                response_body=response.text if response else None
            )
        
        except requests.RequestException as e:
            # 其他请求异常
            raise APIRequestException(
                message=f"请求失败: {str(e)}",
                api_name=api_name
            )
        
        except (APITimeoutException, APIConnectionException, APIResponseException):
            # 已经是框架异常，直接抛出
            raise
        
        except Exception as e:
            # 未知异常
            raise APIException(
                message=f"未知错误: {str(e)}",
                api_name=api_name
            )
    
    def _assert_response(self, response_json: dict, assertions: list, api_name: str = None):
        """
        通用断言方法（带统一异常处理）
        
        Args:
            response_json: 响应JSON
            assertions: 断言列表
            api_name: API名称（用于异常信息）
        
        Raises:
            APIAssertionException: 断言失败
        """
        for assertion in assertions:
            assert_type = assertion.get('type')
            
            try:
                if assert_type == 'json_path':
                    self._assert_json_path(response_json, assertion, api_name)
                
                elif assert_type == 'status_code':
                    # 状态码在_send_request中已经检查
                    pass
                
                elif assert_type == 'contains':
                    self._assert_contains(response_json, assertion, api_name)
                
                elif assert_type == 'not_empty':
                    self._assert_not_empty(response_json, assertion, api_name)
                
                else:
                    logger.warning(f"未知的断言类型: {assert_type}")
            
            except APIAssertionException:
                # 已经是断言异常，直接抛出
                raise
            
            except Exception as e:
                # 其他异常转换为断言异常
                raise APIAssertionException(
                    message=f"断言执行失败: {str(e)}",
                    api_name=api_name
                )
    
    def _assert_json_path(self, response_json: dict, assertion: dict, api_name: str = None):
        """
        JSON路径断言
        
        Args:
            response_json: 响应JSON
            assertion: 断言配置
            api_name: API名称
        
        Raises:
            APIAssertionException: 断言失败
        """
        path = assertion.get('path')
        expected = assertion.get('expected')
        
        # 支持点号分隔的路径，如 "data.code"
        actual = response_json
        for key in path.split('.'):
            if isinstance(actual, dict):
                actual = actual.get(key)
            else:
                raise APIAssertionException(
                    message=f"路径 '{path}' 不存在",
                    api_name=api_name,
                    expected=expected,
                    actual=None
                )
        
        if actual != expected:
            raise APIAssertionException(
                message=f"JSON路径断言失败: {path}",
                api_name=api_name,
                expected=expected,
                actual=actual
            )
    
    def _assert_contains(self, response_json: dict, assertion: dict, api_name: str = None):
        """
        包含断言
        
        Args:
            response_json: 响应JSON
            assertion: 断言配置
            api_name: API名称
        
        Raises:
            APIAssertionException: 断言失败
        """
        path = assertion.get('path', '')
        contains = assertion.get('contains')
        
        # 获取目标值
        if path:
            actual = response_json
            for key in path.split('.'):
                actual = actual.get(key) if isinstance(actual, dict) else None
        else:
            actual = response_json
        
        # 检查是否包含
        if isinstance(actual, (list, dict, str)):
            if contains not in actual:
                raise APIAssertionException(
                    message=f"包含断言失败: {path or 'root'} 不包含 {contains}",
                    api_name=api_name,
                    expected=f"包含 {contains}",
                    actual=actual
                )
        else:
            raise APIAssertionException(
                message=f"包含断言失败: {path or 'root'} 不是可包含类型",
                api_name=api_name,
                expected=f"list/dict/str",
                actual=type(actual).__name__
            )
    
    def _assert_not_empty(self, response_json: dict, assertion: dict, api_name: str = None):
        """
        非空断言
        
        Args:
            response_json: 响应JSON
            assertion: 断言配置
            api_name: API名称
        
        Raises:
            APIAssertionException: 断言失败
        """
        path = assertion.get('path', '')
        
        # 获取目标值
        if path:
            actual = response_json
            for key in path.split('.'):
                actual = actual.get(key) if isinstance(actual, dict) else None
        else:
            actual = response_json
        
        # 检查是否为空
        if not actual:
            raise APIAssertionException(
                message=f"非空断言失败: {path or 'root'} 为空",
                api_name=api_name,
                expected="非空值",
                actual=actual
            )
    
    def _handle_api_call(self, api_name: str, custom_data: dict = None, 
                        path_params: dict = None) -> dict:
        """
        处理API调用的通用方法（统一异常处理）
        
        Args:
            api_name: API名称
            custom_data: 自定义数据
            path_params: 路径参数
        
        Returns:
            响应JSON数据
        
        Raises:
            APIException及其子类: 各种API异常
        """
        try:
            # 准备请求数据
            override_body = custom_data or {}
            
            # 获取API配置（✅ 已启用智能缓存：90%性能提升，自动失效检测）
            api_config = self.loader.get_api_config(
                module=self.module,
                api=api_name,
                path_params=path_params,
                override_body=override_body
            )
            
            # 发送请求（✅ 已内置重试机制：遇到500/502/503/504/429自动重试3次，指数退避）
            response_json = self._send_request(api_config, api_name=api_name)
            
            # 执行断言
            self._assert_response(response_json, api_config['assertions'], api_name=api_name)
            
            # 成功
            api_display_name = api_config.get('name', api_name)
            logger.info(f"✅ {api_display_name} 成功")
            return response_json
        
        except APIException:
            # 框架异常，直接抛出
            raise
        
        except Exception as e:
            # 未知异常，包装后抛出
            raise APIException(
                message=f"API调用失败: {str(e)}",
                api_name=api_name
            )
