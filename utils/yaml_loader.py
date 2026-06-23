# -*- coding:UTF-8 -*-
"""
增强版YAML配置加载器
支持：
1. 模块化API定义
2. 公共配置复用
3. 测试数据管理
4. 环境切换
5. 数据模板
6. 智能缓存机制（性能优化）
"""

import os
import yaml
import time
from typing import Dict, Optional, Any
from functools import lru_cache
from utils.logger import logger
from utils.token_manager import TokenManager, YAML_CONFIG_PATH


class EnhancedYAMLLoader:
    """增强版YAML加载器（带缓存优化）"""
    
    def __init__(self):
        self.config = None
        self.apis = {}
        self.testdata = {}
        self.token = None
        # 缓存相关
        self._file_mtimes = {}  # 文件修改时间缓存
        self._config_cache = {}  # API配置缓存
        self._cache_hits = 0     # 缓存命中次数
        self._cache_misses = 0   # 缓存未命中次数
        self._load_all()
    
    def _load_all(self):
        """加载所有配置文件"""
        # 1. 加载公共配置
        config_path = os.path.join(YAML_CONFIG_PATH, 'config.yaml')
        if os.path.exists(config_path):
            self.config = self._load_yaml_file(config_path)
            self._file_mtimes[config_path] = os.path.getmtime(config_path)
        else:
            logger.warning(f"公共配置文件不存在: {config_path}")
            self.config = {}
        
        # 2. 加载所有API定义
        api_dir = os.path.join(YAML_CONFIG_PATH, 'api')
        if os.path.exists(api_dir):
            for file in os.listdir(api_dir):
                if file.endswith(('.yaml', '.yml')):
                    module_name = file.split('.')[0]
                    file_path = os.path.join(api_dir, file)
                    self.apis[module_name] = self._load_yaml_file(file_path)
                    self._file_mtimes[file_path] = os.path.getmtime(file_path)
                    logger.info(f"✅ 加载API模块: {module_name}")
        
        # 3. 加载所有测试数据
        testdata_dir = os.path.join(YAML_CONFIG_PATH, 'testdata')
        if os.path.exists(testdata_dir):
            for file in os.listdir(testdata_dir):
                if file.endswith(('.yaml', '.yml')):
                    data_name = file.split('.')[0]
                    file_path = os.path.join(testdata_dir, file)
                    self.testdata[data_name] = self._load_yaml_file(file_path)
                    self._file_mtimes[file_path] = os.path.getmtime(file_path)
                    logger.info(f"✅ 加载测试数据: {data_name}")
        
        # 4. 获取token
        self.token = TokenManager().get_token()
        if not self.token:
            raise Exception("Token获取失败")
    
    @lru_cache(maxsize=128)
    def _load_yaml_file(self, file_path: str) -> Dict:
        """
        缓存的YAML文件加载（使用LRU缓存）
        
        Args:
            file_path: YAML文件路径
            
        Returns:
            解析后的YAML数据
        """
        with open(file_path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    
    def _check_file_modified(self, file_path: str) -> bool:
        """
        检查文件是否被修改
        
        Args:
            file_path: 文件路径
            
        Returns:
            True表示文件已修改，False表示未修改
        """
        if not os.path.exists(file_path):
            return False
        
        current_mtime = os.path.getmtime(file_path)
        cached_mtime = self._file_mtimes.get(file_path, 0)
        
        if current_mtime > cached_mtime:
            self._file_mtimes[file_path] = current_mtime
            return True
        return False
    
    def reload_if_modified(self):
        """检查并重新加载被修改的文件"""
        modified = False
        
        # 检查config文件
        config_path = os.path.join(YAML_CONFIG_PATH, 'config.yaml')
        if self._check_file_modified(config_path):
            logger.info(f"🔄 检测到配置文件修改，重新加载: {config_path}")
            self._load_yaml_file.cache_clear()  # 清除缓存
            modified = True
        
        # 检查API文件
        api_dir = os.path.join(YAML_CONFIG_PATH, 'api')
        if os.path.exists(api_dir):
            for file in os.listdir(api_dir):
                if file.endswith(('.yaml', '.yml')):
                    file_path = os.path.join(api_dir, file)
                    if self._check_file_modified(file_path):
                        logger.info(f"🔄 检测到API文件修改，重新加载: {file}")
                        self._load_yaml_file.cache_clear()
                        modified = True
        
        if modified:
            self._config_cache.clear()  # 清除配置缓存
            self._load_all()  # 重新加载所有配置

    
    def get_base_url(self) -> str:
        """获取当前环境的base_url"""
        current_env = self.config.get('current_env', 'staging')
        env_config = self.config.get('environments', {}).get(current_env, {})
        return env_config.get('base_url', '')
    
    def get_common_headers(self) -> Dict:
        """获取公共headers"""
        headers = self.config.get('default_headers', {}).copy()
        # 自动填充token
        if 'authorization' in headers:
            headers['authorization'] = self.token
        return headers
    
    def get_token(self) -> str:
        """获取token"""
        if not self.token:
            self.token = TokenManager().get_token()
        return self.token
    
    def get_api_config(
        self, 
        module: str, 
        api: str, 
        path_params: Optional[Dict] = None,
        override_body: Optional[Dict] = None,
        override_headers: Optional[Dict] = None
    ) -> Dict:
        """
        获取接口配置（带缓存优化）
        
        Args:
            module: 模块名 (如: merchants)
            api: 接口名 (如: save, list)
            path_params: 路径参数 {merchant_no: "123"}
            override_body: 覆盖请求体数据
            override_headers: 覆盖请求头
        
        Returns:
            完整的接口配置字典
        """
        # 生成缓存键（不包含动态数据）
        cache_key = f"{module}:{api}"
        if path_params:
            cache_key += f":{str(sorted(path_params.items()))}"
        
        # 尝试从缓存获取基础配置
        if cache_key in self._config_cache and not override_body and not override_headers:
            self._cache_hits += 1
            logger.debug(f"📦 缓存命中: {cache_key} (命中率: {self.get_cache_hit_rate():.1f}%)")
            return self._config_cache[cache_key].copy()
        
        self._cache_misses += 1
        
        # 获取API定义
        if module not in self.apis:
            raise ValueError(f"模块 [{module}] 不存在")
        
        module_config = self.apis[module]
        if 'apis' not in module_config or api not in module_config['apis']:
            available_apis = list(module_config.get('apis', {}).keys())
            raise ValueError(f"接口 [{api}] 不存在，可用接口: {available_apis}")
        
        api_config = module_config['apis'][api]
        
        # 构建URL
        path = api_config.get('path', '')
        if path_params:
            for key, value in path_params.items():
                path = path.replace(f'{{{key}}}', str(value))
        
        base_url = self.get_base_url()
        url = f"{base_url.rstrip('/')}/{path.lstrip('/')}"
        
        # 合并headers
        headers = self.get_common_headers()
        if 'headers' in api_config:
            headers.update(api_config['headers'])
        if override_headers:
            headers.update(override_headers)
        
        # 处理请求体
        method = api_config.get('method', 'GET')
        body_type = api_config.get('body_type', 'params')
        default_body = api_config.get('default_body', {})
        
        # 合并请求体数据
        final_body = {**default_body, **(override_body or {})}
        
        # 替换时间戳等占位符
        final_body = self._replace_placeholders(final_body)
        
        result = {
            'url': url,
            'method': method,
            'headers': headers,
            'body_type': body_type,
            'assertions': api_config.get('assertions', [])
        }
        
        # 根据body_type设置数据
        if body_type == 'json':
            result['json'] = final_body
        elif body_type == 'form':
            result['data'] = final_body
        else:  # params
            result['params'] = final_body
        
        # 缓存配置（仅当没有override时）
        if not override_body and not override_headers:
            self._config_cache[cache_key] = result.copy()
        
        return result
    
    def get_testdata(self, data_name: str, case_name: str) -> Dict:
        """
        获取测试数据
        
        Args:
            data_name: 数据文件名 (如: merchants_testdata)
            case_name: 测试用例名 (如: normal.save_merchant_1)
        
        Returns:
            测试数据字典
        """
        if data_name not in self.testdata:
            raise ValueError(f"测试数据文件 [{data_name}] 不存在")
        
        # 支持点号分隔的多级访问
        data = self.testdata[data_name]
        for key in case_name.split('.'):
            if key not in data:
                raise ValueError(f"测试用例 [{case_name}] 不存在于 [{data_name}]")
            data = data[key]
        
        # 替换占位符
        return self._replace_placeholders(data)
    
    def _replace_placeholders(self, data: Any) -> Any:
        """递归替换数据中的占位符"""
        if isinstance(data, dict):
            return {k: self._replace_placeholders(v) for k, v in data.items()}
        elif isinstance(data, list):
            return [self._replace_placeholders(item) for item in data]
        elif isinstance(data, str):
            # 替换时间戳
            if '{timestamp}' in data:
                data = data.replace('{timestamp}', str(int(time.time())))
            # 替换日期
            if '{date}' in data:
                data = data.replace('{date}', time.strftime('%Y-%m-%d'))
            # 替换时间
            if '{time}' in data:
                data = data.replace('{time}', time.strftime('%H:%M:%S'))
            return data
        return data
    
    def get_cache_hit_rate(self) -> float:
        """
        获取缓存命中率
        
        Returns:
            缓存命中率（百分比）
        """
        total = self._cache_hits + self._cache_misses
        if total == 0:
            return 0.0
        return (self._cache_hits / total) * 100
    
    def get_cache_stats(self) -> Dict:
        """
        获取缓存统计信息
        
        Returns:
            缓存统计字典
        """
        return {
            'cache_hits': self._cache_hits,
            'cache_misses': self._cache_misses,
            'hit_rate': f"{self.get_cache_hit_rate():.2f}%",
            'cached_configs': len(self._config_cache),
            'cached_files': len(self._file_mtimes)
        }
    
    def clear_cache(self):
        """清除所有缓存"""
        self._config_cache.clear()
        self._load_yaml_file.cache_clear()
        self._cache_hits = 0
        self._cache_misses = 0
        logger.info("🧹 已清除所有缓存")
    
    def print_cache_stats(self):
        """打印缓存统计信息"""
        stats = self.get_cache_stats()
        logger.info("=" * 50)
        logger.info("📊 YAML加载器缓存统计")
        logger.info("=" * 50)
        logger.info(f"  缓存命中次数: {stats['cache_hits']}")
        logger.info(f"  缓存未命中次数: {stats['cache_misses']}")
        logger.info(f"  缓存命中率: {stats['hit_rate']}")
        logger.info(f"  已缓存配置数: {stats['cached_configs']}")
        logger.info(f"  已缓存文件数: {stats['cached_files']}")
        logger.info("=" * 50)


# 单例模式
_loader_instance = None

def get_yaml_loader() -> EnhancedYAMLLoader:
    """获取YAML加载器单例"""
    global _loader_instance
    if _loader_instance is None:
        _loader_instance = EnhancedYAMLLoader()
    return _loader_instance

