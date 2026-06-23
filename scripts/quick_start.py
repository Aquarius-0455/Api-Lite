# -*- coding:UTF-8 -*-
"""
快速启动脚本
提供便捷的命令行入口
"""

import sys
import os
from pathlib import Path

# 添加项目根目录到路径
current_dir = Path(__file__).resolve().parent
project_root = current_dir.parent
sys.path.insert(0, str(project_root))

from scripts.api_generator import APIGenerator


def print_banner():
    """打印欢迎横幅"""
    print("""
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║             🚀 API & TestCase 自动生成工具 v1.0.0               ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
    """)


def print_menu():
    """打印主菜单"""
    print("\n" + "=" * 60)
    print("请选择功能：")
    print("=" * 60)
    print()
    print("📝 API生成器")
    print("  1. 扫描所有YAML并生成（插入模式 - 推荐）")
    print("  2. 扫描所有YAML并生成（文件模式 - 覆盖）")
    print("  3. 指定YAML文件生成（插入模式）")
    print("  4. 指定YAML文件生成（文件模式）")
    print("  5. 指定YAML和API生成（插入模式）")
    print()
    print("📚 帮助")
    print("  6. 查看使用说明")
    print("  7. 查看示例")
    print()
    print("  0. 退出")
    print()
    print("=" * 60)


def show_help():
    """显示帮助信息"""
    print("\n" + "=" * 60)
    print("💡 使用说明")
    print("=" * 60)
    print("""
本工具用于从YAML配置文件自动生成API类和测试用例。

核心概念：
---------
1. 文件级别生成：生成完整的文件，可选择是否覆盖现有文件
2. 接口级别生成：只生成新增的方法，智能插入到现有文件中

推荐工作流：
-----------
1. 首次使用：选择选项1，扫描所有YAML并生成
2. 新增模块：选择选项3，指定YAML文件生成
3. 精确控制：选择选项5，指定要生成的API

YAML文件位置：
-------------
resources/api/*.yaml

生成文件位置：
-------------
apis/*_api.py       - API类文件
case/test_*.py      - 测试用例文件

详细文档：
---------
请查看 scripts/README.md
    """)
    input("\n按回车键返回主菜单...")


def show_examples():
    """显示使用示例"""
    print("\n" + "=" * 60)
    print("📖 使用示例")
    print("=" * 60)
    print("""
示例1：新增一个完整的模块
------------------------
1. 创建 resources/api/products.yaml
2. 运行本工具，选择选项3
3. 输入文件名：products.yaml
4. 自动生成：
   - apis/products_api.py
   - case/test_products.py

示例2：在现有模块中新增接口
--------------------------
1. 编辑 resources/api/merchants.yaml，添加新接口
2. 运行本工具，选择选项5
3. 输入文件名：merchants.yaml
4. 输入API名称：export
5. 新方法自动插入到现有文件

示例3：批量新增多个接口
----------------------
1. 在YAML中添加多个新接口
2. 运行本工具，选择选项5
3. 输入文件名：merchants.yaml
4. 输入API名称：export,import,batch_delete
5. 三个方法一次性插入到现有文件

YAML配置示例：
-------------
module: "products"
description: "产品管理相关接口"

apis:
  list:
    name: "产品列表"
    path: "/api/products"
    method: "GET"
    body_type: "params"
    default_body:
      pageNo: 1
      pageSize: 10
    assertions:
      - type: "status_code"
        expected: 200
      - type: "json_path"
        path: "code"
        expected: 200
    """)
    input("\n按回车键返回主菜单...")


def handle_choice(choice: str):
    """处理用户选择"""
    generator = APIGenerator()
    
    if choice == '1':
        # 扫描所有YAML并生成（插入模式）
        print("\n🚀 开始扫描并生成...")
        generator.scan_and_generate_all(mode='insert', overwrite=False)
        input("\n✅ 完成！按回车键返回主菜单...")
    
    elif choice == '2':
        # 扫描所有YAML并生成（文件模式）
        print("\n⚠️ 警告：此操作将覆盖所有现有文件！")
        confirm = input("确认继续吗？(yes/no): ").strip().lower()
        if confirm == 'yes':
            print("\n🚀 开始扫描并生成...")
            generator.scan_and_generate_all(mode='file', overwrite=True)
            input("\n✅ 完成！按回车键返回主菜单...")
        else:
            print("\n❌ 已取消操作")
            input("\n按回车键返回主菜单...")
    
    elif choice == '3':
        # 指定YAML文件生成（插入模式）
        print("\n📝 指定YAML文件生成（插入模式）")
        yaml_file = input("请输入YAML文件名（如 merchants.yaml）: ").strip()
        if yaml_file:
            print(f"\n🚀 开始生成 {yaml_file}...")
            generator.generate_from_yaml(yaml_file, mode='insert')
            input("\n✅ 完成！按回车键返回主菜单...")
        else:
            print("\n❌ 文件名不能为空")
            input("\n按回车键返回主菜单...")
    
    elif choice == '4':
        # 指定YAML文件生成（文件模式）
        print("\n📝 指定YAML文件生成（文件模式）")
        yaml_file = input("请输入YAML文件名（如 merchants.yaml）: ").strip()
        if yaml_file:
            overwrite = input("是否覆盖现有文件？(yes/no): ").strip().lower() == 'yes'
            print(f"\n🚀 开始生成 {yaml_file}...")
            generator.generate_from_yaml(yaml_file, mode='file', overwrite=overwrite)
            input("\n✅ 完成！按回车键返回主菜单...")
        else:
            print("\n❌ 文件名不能为空")
            input("\n按回车键返回主菜单...")
    
    elif choice == '5':
        # 指定YAML和API生成
        print("\n📝 指定YAML和API生成（插入模式）")
        yaml_file = input("请输入YAML文件名（如 merchants.yaml）: ").strip()
        if yaml_file:
            api_names_str = input("请输入API名称（多个用逗号分隔，如 save,list）: ").strip()
            if api_names_str:
                api_names = [name.strip() for name in api_names_str.split(',')]
                print(f"\n🚀 开始生成 {len(api_names)} 个API...")
                generator.generate_from_yaml(yaml_file, mode='insert', api_names=api_names)
                input("\n✅ 完成！按回车键返回主菜单...")
            else:
                print("\n❌ API名称不能为空")
                input("\n按回车键返回主菜单...")
        else:
            print("\n❌ 文件名不能为空")
            input("\n按回车键返回主菜单...")
    
    elif choice == '6':
        # 查看使用说明
        show_help()
    
    elif choice == '7':
        # 查看示例
        show_examples()
    
    elif choice == '0':
        # 退出
        print("\n👋 再见！")
        return False
    
    else:
        print("\n❌ 无效的选项，请重新选择")
        input("\n按回车键返回主菜单...")
    
    return True


def main():
    """主函数"""
    print_banner()
    
    while True:
        # 清屏（可选）
        # os.system('cls' if os.name == 'nt' else 'clear')
        
        print_menu()
        choice = input("请输入选项 (0-7): ").strip()
        
        if not handle_choice(choice):
            break


if __name__ == '__main__':
    main()
