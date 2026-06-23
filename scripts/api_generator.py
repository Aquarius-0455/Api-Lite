# -*- coding:UTF-8 -*-
"""
API和测试用例自动生成器
功能：
1. 监控resources/api目录下的YAML文件
2. 自动生成API类代码
3. 自动生成测试用例代码
4. 支持接口级别和文件级别的生成控制
"""

import os
import yaml
import re
from typing import Dict, List, Optional
from pathlib import Path


class APIGenerator:
    """API和测试用例生成器"""
    
    def __init__(self, project_root: str = None):
        """
        初始化生成器
        
        Args:
            project_root: 项目根目录，默认为当前文件的上级目录
        """
        if project_root is None:
            # 获取当前脚本的上级目录作为项目根目录
            current_file = Path(__file__).resolve()
            self.project_root = current_file.parent.parent
        else:
            self.project_root = Path(project_root)
        
        self.resources_api_dir = self.project_root / "resources" / "api"
        self.apis_dir = self.project_root / "apis"
        self.case_dir = self.project_root / "case"
        
        # 确保目录存在
        self.apis_dir.mkdir(exist_ok=True)
        self.case_dir.mkdir(exist_ok=True)
    
    def load_yaml_config(self, yaml_file: Path) -> Dict:
        """加载YAML配置文件"""
        with open(yaml_file, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    
    def get_existing_api_methods(self, api_file: Path) -> List[str]:
        """获取已存在的API方法列表"""
        if not api_file.exists():
            return []
        
        with open(api_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 使用正则提取所有方法名
        pattern = r'def\s+(\w+)\s*\('
        methods = re.findall(pattern, content)
        # 过滤掉私有方法
        return [m for m in methods if not m.startswith('_')]
    
    def get_existing_test_methods(self, test_file: Path) -> List[str]:
        """获取已存在的测试方法列表"""
        if not test_file.exists():
            return []
        
        with open(test_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 使用正则提取所有测试方法名
        pattern = r'def\s+(test_\w+)\s*\('
        return re.findall(pattern, content)
    
    def generate_api_method(self, api_name: str, api_config: Dict) -> str:
        """
        生成单个API方法代码
        
        Args:
            api_name: API名称
            api_config: API配置
        
        Returns:
            生成的方法代码
        """
        method_name = api_config.get('name', api_name)
        path = api_config.get('path', '')
        http_method = api_config.get('method', 'GET')
        body_type = api_config.get('body_type', 'params')
        path_params = api_config.get('path_params', [])
        
        # 判断是否需要path_params参数
        has_path_params = len(path_params) > 0
        
        # 生成方法签名
        params = []
        if has_path_params:
            # 为每个path_param生成参数，默认值为None
            for param in path_params:
                params.append(f"{param}: str = None")
        
        params.append("custom_data: dict = None")
        params_str = ", ".join(params)
        
        # 生成方法体
        code = f'''    def {api_name}(self, {params_str}):
        """
        {method_name}
        
        Args:
'''
        
        # 添加参数说明
        if has_path_params:
            for param in path_params:
                code += f'            {param}: {param}参数（可选）\n'
        code += f'''            custom_data: 自定义数据（可选）
        
        Returns:
            响应JSON数据
        
        Raises:
            APIException及其子类: 各种API异常
        """
'''
        
        # 处理path_params
        if has_path_params:
            code += f'''        # 准备路径参数
        path_params = {{}}
'''
            for param in path_params:
                code += f'''        if {param}:
            path_params['{param}'] = {param}
'''
            code += '''        
'''
        
        # 准备请求数据和调用
        code += f'''        try:
            # 使用BaseAPI的统一异常处理
            response_json = self._handle_api_call(
                api_name='{api_name}',
'''
        
        if has_path_params:
            code += f'''                path_params=path_params,
'''
        
        code += f'''                custom_data=custom_data
            )
            
            # 成功
            print(f"✅ {method_name}成功")
            print(f"响应结果: {{response_json}}")
            return response_json
        
        except APIException as e:
            # 框架异常，已经格式化好
            print(str(e))
            logger.error(str(e))
            raise
    
'''
        return code

    
    def generate_api_class(self, module_name: str, yaml_config: Dict, 
                          api_methods_to_generate: Optional[List[str]] = None) -> str:
        """
        生成完整的API类代码
        
        Args:
            module_name: 模块名称
            yaml_config: YAML配置
            api_methods_to_generate: 要生成的API方法列表，None表示全部生成
        
        Returns:
            生成的类代码
        """
        class_name = f"{module_name.capitalize()}API"
        description = yaml_config.get('description', f'{module_name}模块API')
        apis = yaml_config.get('apis', {})
        
        # 如果指定了要生成的方法，则只生成这些方法
        if api_methods_to_generate:
            apis = {k: v for k, v in apis.items() if k in api_methods_to_generate}
        
        # 生成文件头
        code = f'''# -*- coding:UTF-8 -*-
"""
{description}
使用YAML配置自动生成
"""

from utils.base_api import BaseAPI
from utils.logger import logger
from utils.exceptions import APIException


class {class_name}(BaseAPI):
    """{description}"""
    
    def __init__(self):
        super().__init__(module="{module_name}")
    
'''
        
        # 生成所有API方法
        for api_name, api_config in apis.items():
            code += self.generate_api_method(api_name, api_config)
        
        return code

    
    def generate_test_method(self, api_name: str, api_config: Dict, priority: int) -> str:
        """
        生成单个测试方法代码
        
        Args:
            api_name: API名称
            api_config: API配置
            priority: 优先级
        
        Returns:
            生成的测试方法代码
        """
        method_name = api_config.get('name', api_name)
        
        code = f'''    @priority({priority})
    def test_{api_name}(self):
        """{method_name}"""
        self.api.{api_name}()
    
'''
        return code
    
    def generate_test_class(self, module_name: str, yaml_config: Dict,
                           test_methods_to_generate: Optional[List[str]] = None,
                           start_priority: int = 1) -> str:
        """
        生成完整的测试类代码
        
        Args:
            module_name: 模块名称
            yaml_config: YAML配置
            test_methods_to_generate: 要生成的测试方法列表，None表示全部生成
            start_priority: 起始优先级
        
        Returns:
            生成的测试类代码
        """
        class_name = f"{module_name.capitalize()}_Case"
        api_class_name = f"{module_name.capitalize()}API"
        description = yaml_config.get('description', f'{module_name}模块测试')
        apis = yaml_config.get('apis', {})
        
        # 如果指定了要生成的方法，则只生成这些方法
        if test_methods_to_generate:
            apis = {k: v for k, v in apis.items() if k in test_methods_to_generate}
        
        # 生成文件头
        code = f'''# -*- coding:UTF-8 -*-
"""
{description}
自动生成的测试用例
"""

import unittest
from apis.{module_name}_api import {api_class_name}
from utils.yaml_loader import get_yaml_loader
from utils.test_order import priority


@priority({start_priority})
class {class_name}(unittest.TestCase):
    """{description}"""
    
    @classmethod
    def setUpClass(cls):
        cls.api = {api_class_name}()
        cls.loader = get_yaml_loader()
    
'''
        
        # 生成所有测试方法
        for idx, (api_name, api_config) in enumerate(apis.items(), start=1):
            code += self.generate_test_method(api_name, api_config, idx)
        
        return code
    
    def insert_api_methods(self, api_file: Path, module_name: str, 
                          yaml_config: Dict, api_names: List[str]):
        """
        将新的API方法插入到现有API文件中
        
        Args:
            api_file: API文件路径
            module_name: 模块名称
            yaml_config: YAML配置
            api_names: 要插入的API方法名列表
        """
        if not api_file.exists():
            print(f"❌ API文件不存在: {api_file}")
            return
        
        # 读取现有文件
        with open(api_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 生成新方法
        new_methods = ""
        apis = yaml_config.get('apis', {})
        for api_name in api_names:
            if api_name in apis:
                new_methods += self.generate_api_method(api_name, apis[api_name])
        
        # 在类的最后插入新方法（在最后一个方法之后）
        # 找到类的结束位置（文件末尾或下一个类定义）
        lines = content.split('\n')
        insert_position = len(lines)
        
        # 移除末尾的空行
        while insert_position > 0 and lines[insert_position - 1].strip() == '':
            insert_position -= 1
        
        # 插入新方法
        lines.insert(insert_position, new_methods.rstrip('\n'))
        
        # 写回文件
        with open(api_file, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))
        
        print(f"✅ 已将 {len(api_names)} 个API方法插入到 {api_file.name}")
    
    def insert_test_methods(self, test_file: Path, module_name: str,
                           yaml_config: Dict, api_names: List[str], start_priority: int = 100):
        """
        将新的测试方法插入到现有测试文件中
        
        Args:
            test_file: 测试文件路径
            module_name: 模块名称
            yaml_config: YAML配置
            api_names: 要插入的API方法名列表
            start_priority: 起始优先级
        """
        if not test_file.exists():
            print(f"❌ 测试文件不存在: {test_file}")
            return
        
        # 读取现有文件
        with open(test_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 生成新测试方法
        new_methods = ""
        apis = yaml_config.get('apis', {})
        for idx, api_name in enumerate(api_names, start=start_priority):
            if api_name in apis:
                new_methods += self.generate_test_method(api_name, apis[api_name], idx)
        
        # 在类的最后插入新方法
        lines = content.split('\n')
        insert_position = len(lines)
        
        # 移除末尾的空行
        while insert_position > 0 and lines[insert_position - 1].strip() == '':
            insert_position -= 1
        
        # 插入新方法
        lines.insert(insert_position, new_methods.rstrip('\n'))
        
        # 写回文件
        with open(test_file, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))
        
        print(f"✅ 已将 {len(api_names)} 个测试方法插入到 {test_file.name}")
    
    def generate_from_yaml(self, yaml_file: str, mode: str = 'file',
                          api_names: Optional[List[str]] = None,
                          overwrite: bool = False):
        """
        从YAML文件生成API和测试用例
        
        Args:
            yaml_file: YAML文件名（不含路径）
            mode: 生成模式
                - 'file': 文件级别，生成新文件或覆盖整个文件
                - 'insert': 接口级别，插入到现有文件
            api_names: 要生成的API名称列表，None表示全部生成
            overwrite: 是否覆盖现有文件（仅在mode='file'时有效）
        """
        # 加载YAML配置
        yaml_path = self.resources_api_dir / yaml_file
        if not yaml_path.exists():
            print(f"❌ YAML文件不存在: {yaml_path}")
            return
        
        yaml_config = self.load_yaml_config(yaml_path)
        module_name = yaml_config.get('module', yaml_file.split('.')[0])
        
        # 确定要生成的API列表
        all_apis = list(yaml_config.get('apis', {}).keys())
        if api_names is None:
            apis_to_generate = all_apis
        else:
            apis_to_generate = [api for api in api_names if api in all_apis]
        
        if not apis_to_generate:
            print(f"⚠️ 没有需要生成的API")
            return
        
        # API文件和测试文件路径
        api_file = self.apis_dir / f"{module_name}_api.py"
        test_file = self.case_dir / f"test_{module_name}.py"
        
        if mode == 'file':
            # 文件级别生成
            if api_file.exists() and not overwrite:
                print(f"⚠️ API文件已存在: {api_file.name}，使用 overwrite=True 覆盖")
            else:
                # 生成API类
                api_code = self.generate_api_class(module_name, yaml_config, apis_to_generate)
                with open(api_file, 'w', encoding='utf-8') as f:
                    f.write(api_code)
                print(f"✅ 已生成API文件: {api_file.name}")
            
            if test_file.exists() and not overwrite:
                print(f"⚠️ 测试文件已存在: {test_file.name}，使用 overwrite=True 覆盖")
            else:
                # 生成测试类
                test_code = self.generate_test_class(module_name, yaml_config, apis_to_generate)
                with open(test_file, 'w', encoding='utf-8') as f:
                    f.write(test_code)
                print(f"✅ 已生成测试文件: {test_file.name}")
        
        elif mode == 'insert':
            # 接口级别插入
            # 检查哪些API方法不存在
            existing_api_methods = self.get_existing_api_methods(api_file)
            new_api_methods = [api for api in apis_to_generate if api not in existing_api_methods]
            
            if new_api_methods:
                if api_file.exists():
                    self.insert_api_methods(api_file, module_name, yaml_config, new_api_methods)
                else:
                    # 如果文件不存在，创建新文件
                    api_code = self.generate_api_class(module_name, yaml_config, new_api_methods)
                    with open(api_file, 'w', encoding='utf-8') as f:
                        f.write(api_code)
                    print(f"✅ 已创建API文件: {api_file.name}")
            else:
                print(f"ℹ️ 所有API方法已存在于 {api_file.name}")
            
            # 检查哪些测试方法不存在
            existing_test_methods = self.get_existing_test_methods(test_file)
            test_method_names = [f"test_{api}" for api in apis_to_generate]
            new_test_methods = [api for api in apis_to_generate 
                               if f"test_{api}" not in existing_test_methods]
            
            if new_test_methods:
                if test_file.exists():
                    self.insert_test_methods(test_file, module_name, yaml_config, new_test_methods)
                else:
                    # 如果文件不存在，创建新文件
                    test_code = self.generate_test_class(module_name, yaml_config, new_test_methods)
                    with open(test_file, 'w', encoding='utf-8') as f:
                        f.write(test_code)
                    print(f"✅ 已创建测试文件: {test_file.name}")
            else:
                print(f"ℹ️ 所有测试方法已存在于 {test_file.name}")
        
        else:
            print(f"❌ 不支持的模式: {mode}，请使用 'file' 或 'insert'")
    
    def scan_and_generate_all(self, mode: str = 'insert', overwrite: bool = False):
        """
        扫描所有YAML文件并生成API和测试用例
        
        Args:
            mode: 生成模式 ('file' 或 'insert')
            overwrite: 是否覆盖现有文件
        """
        if not self.resources_api_dir.exists():
            print(f"❌ API配置目录不存在: {self.resources_api_dir}")
            return
        
        yaml_files = list(self.resources_api_dir.glob("*.yaml")) + \
                     list(self.resources_api_dir.glob("*.yml"))
        
        if not yaml_files:
            print(f"⚠️ 未找到YAML配置文件")
            return
        
        print(f"📁 找到 {len(yaml_files)} 个YAML配置文件")
        print("=" * 60)
        
        for yaml_file in yaml_files:
            print(f"\n处理: {yaml_file.name}")
            print("-" * 60)
            self.generate_from_yaml(yaml_file.name, mode=mode, overwrite=overwrite)


def main():
    """主函数 - 提供命令行交互"""
    import sys
    
    generator = APIGenerator()
    
    if len(sys.argv) == 1:
        # 交互模式
        print("=" * 60)
        print("API和测试用例自动生成器")
        print("=" * 60)
        print("\n请选择操作模式：")
        print("1. 扫描所有YAML文件并生成（插入模式）")
        print("2. 扫描所有YAML文件并生成（文件模式，覆盖）")
        print("3. 指定YAML文件生成（插入模式）")
        print("4. 指定YAML文件生成（文件模式）")
        print("5. 指定YAML文件和API名称生成（插入模式）")
        
        choice = input("\n请输入选项 (1-5): ").strip()
        
        if choice == '1':
            generator.scan_and_generate_all(mode='insert', overwrite=False)
        
        elif choice == '2':
            confirm = input("⚠️ 此操作将覆盖所有现有文件，确认吗？(yes/no): ").strip().lower()
            if confirm == 'yes':
                generator.scan_and_generate_all(mode='file', overwrite=True)
            else:
                print("已取消操作")
        
        elif choice == '3':
            yaml_file = input("请输入YAML文件名（如 merchants.yaml）: ").strip()
            generator.generate_from_yaml(yaml_file, mode='insert')
        
        elif choice == '4':
            yaml_file = input("请输入YAML文件名（如 merchants.yaml）: ").strip()
            overwrite = input("是否覆盖现有文件？(yes/no): ").strip().lower() == 'yes'
            generator.generate_from_yaml(yaml_file, mode='file', overwrite=overwrite)
        
        elif choice == '5':
            yaml_file = input("请输入YAML文件名（如 merchants.yaml）: ").strip()
            api_names_str = input("请输入API名称（多个用逗号分隔，如 save,list）: ").strip()
            api_names = [name.strip() for name in api_names_str.split(',')]
            generator.generate_from_yaml(yaml_file, mode='insert', api_names=api_names)
        
        else:
            print("❌ 无效的选项")
    
    else:
        # 命令行模式
        print("命令行模式暂未实现，请直接运行脚本进入交互模式")


if __name__ == '__main__':
    main()
