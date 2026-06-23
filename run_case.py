# -*- coding:UTF-8 -*-
"""
统一测试运行器
支持串行、文件级并发、用例级并发三种模式
"""

import unittest
import os
import datetime
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from htmltestrunner import HTMLTestRunnerLit
from utils.test_order import OrderedTestLoader
from utils.logger import logger


BASE_DIR = os.path.dirname(os.path.realpath(__file__))
TEST_DIR = os.path.join(BASE_DIR, "case")
REPORT_DIR = os.path.join(BASE_DIR, "reports")


# ==========================================
# 🚀 运行配置 (修改此处变量即可控制运行模式)
# ==========================================
# 0: 交互式菜单 (默认)
# 1: 串行执行
# 2: 文件级并发
# 3: 用例级并发
# 4: 全部执行
RUN_MODE = 1
# ==========================================


def print_result_summary(result, report_path, mode_name):
    """打印统一的执行结果摘要。"""
    failures = len(result.failures)
    errors = len(result.errors)
    skipped = len(getattr(result, "skipped", []))
    success = result.testsRun - failures - errors - skipped
    passed = failures == 0 and errors == 0

    print("\n" + "=" * 60)
    print(f"{mode_name}完成")
    print(f"总计: {result.testsRun}")
    print(f"成功: {success}")
    print(f"失败: {failures}")
    print(f"错误: {errors}")
    print(f"跳过: {skipped}")
    print(f"报告: {report_path}")
    print(f"请求日志: {os.path.join(BASE_DIR, 'log', 'requests.log')}")
    if not passed:
        print(f"错误日志: {os.path.join(BASE_DIR, 'log', 'error.log')}")
    print("=" * 60)


def run_serial():
    """串行执行（支持@priority顺序）"""
    print("\n" + "=" * 60)
    print("串行执行模式")
    print("=" * 60)

    os.makedirs(REPORT_DIR, exist_ok=True)
    
    # 使用OrderedTestLoader支持优先级排序
    loader = OrderedTestLoader()
    test_suite = loader.discover(TEST_DIR, pattern="test_*.py")
    
    # 生成报告
    report_path = os.path.join(REPORT_DIR, "api_report.html")
    
    with open(report_path, 'wb') as fp:
        runner = HTMLTestRunnerLit(
            stream=fp,
            title='《自动化测试报告》',
            description='LIT PRO',
            tester="QA",
            verbosity=2
        )
        result = runner.run(test_suite)
    
    print_result_summary(result, report_path, "串行测试")
    
    return result


def run_file_concurrent(workers=None):
    """文件级并发（多个.py文件并发执行）"""
    print("\n" + "=" * 60)
    print("文件级并发模式")
    print("=" * 60)

    os.makedirs(REPORT_DIR, exist_ok=True)
    
    # 自动计算并发数
    if workers is None:
        cpu_count = os.cpu_count() or 4
        workers = min(cpu_count, 5)
    
    print(f"并发数: {workers}")
    
    # 发现所有测试文件
    test_files = list(Path(TEST_DIR).glob("test_*.py"))
    print(f"发现 {len(test_files)} 个测试文件")
    
    loader = unittest.TestLoader()
    results = []
    result_lock = threading.Lock()
    
    def run_file(file_path):
        # 导入并运行文件
        import importlib.util
        spec = importlib.util.spec_from_file_location("test_module", file_path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        
        suite = loader.loadTestsFromModule(module)
        result = unittest.TestResult()
        suite.run(result)
        
        with result_lock:
            results.append((file_path.name, result))
        
        return file_path.name, result
    
    # 并发执行文件
    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = [executor.submit(run_file, f) for f in test_files]
        for future in as_completed(futures):
            name, _ = future.result()
            print(f"  完成: {name}")
    
    # 合并结果
    combined = unittest.TestResult()
    for _, r in results:
        combined.testsRun += r.testsRun
        combined.failures.extend(r.failures)
        combined.errors.extend(r.errors)
        combined.skipped.extend(r.skipped)
    
    # 生成报告
    report_path = os.path.join(REPORT_DIR, "api_report.html")
    
    suite = loader.discover(TEST_DIR, pattern="test_*.py")
    with open(report_path, 'wb') as fp:
        runner = HTMLTestRunnerLit(
            stream=fp,
            title=f'《自动化测试报告》',
            # description=f'文件级并发数: {workers}',
            description='LIT PRO',
            verbosity=2
        )
        runner.run(suite)
    
    print_result_summary(combined, report_path, "文件级并发测试")
    
    return combined


def run_case_concurrent(workers=None):
    """用例级并发（所有测试用例并发执行）"""
    print("\n" + "=" * 60)
    print("用例级并发模式")
    print("=" * 60)

    os.makedirs(REPORT_DIR, exist_ok=True)
    
    # 自动计算并发数
    if workers is None:
        cpu_count = os.cpu_count() or 4
        workers = min(cpu_count * 2, 10)
    
    print(f"并发数: {workers}")
    
    # 加载所有测试
    loader = unittest.TestLoader()
    suite = loader.discover(TEST_DIR, pattern="test_*.py")
    
    # 提取所有用例
    all_tests = []
    def extract(s):
        for t in s:
            if isinstance(t, unittest.TestSuite):
                extract(t)
            else:
                all_tests.append(t)
    extract(suite)
    
    print(f"发现 {len(all_tests)} 个测试用例")
    
    # 并发执行
    final_result = unittest.TestResult()
    lock = threading.Lock()
    completed = 0
    
    def run_test(test):
        nonlocal completed
        r = unittest.TestResult()
        test.run(r)
        with lock:
            final_result.testsRun += r.testsRun
            final_result.failures.extend(r.failures)
            final_result.errors.extend(r.errors)
            final_result.skipped.extend(r.skipped)
            completed += 1
            if completed % 10 == 0:
                print(f"  进度: {completed}/{len(all_tests)}")
    
    with ThreadPoolExecutor(max_workers=workers) as executor:
        list(executor.map(run_test, all_tests))
    
    # 生成报告
    report_path = os.path.join(REPORT_DIR, "api_report.html")
    
    with open(report_path, 'wb') as fp:
        runner = HTMLTestRunnerLit(
            stream=fp,
            title=f'《自动化测试报告》',
            # description=f'用例级并发数: {workers}',
            description='LIT PRO',
            verbosity=2
        )
        runner.run(suite)
    
    print_result_summary(final_result, report_path, "用例级并发测试")
    
    return final_result


def show_menu():
    """显示菜单"""
    print("\n" + "=" * 60)
    print("🚀 测试运行器")
    print("=" * 60)
    print("\n请选择执行模式：")
    print("\n  1. 串行执行 (支持@priority顺序)")
    print("  2. 文件级并发 (多个.py文件并发)")
    print("  3. 用例级并发 (所有用例并发)")
    print("  4. 全部执行 (依次执行三种模式)")
    print("\n  0. 退出")
    print("\n" + "=" * 60)


def main():
    """主函数"""
    while True:
        show_menu()
        
        try:
            choice = input("\n请输入选项 (0-4): ").strip()
            
            if choice == '0':
                print("\n👋 再见！")
                break
            
            elif choice == '1':
                run_serial()
            
            elif choice == '2':
                run_file_concurrent()
            
            elif choice == '3':
                run_case_concurrent()
            
            elif choice == '4':
                print("\n🚀 开始全部执行...")
                run_serial()
                run_file_concurrent()
                run_case_concurrent()
                print("\n✅ 全部执行完成！")
            
            else:
                print("\n❌ 无效选项，请重新选择")
                continue
            
            # 询问是否继续
            cont = input("\n是否继续测试？(y/n): ").strip().lower()
            if cont != 'y':
                print("\n👋 再见！")
                break
        
        except KeyboardInterrupt:
            print("\n\n👋 已取消，再见！")
            break
        except Exception as e:
            print(f"\n❌ 错误: {e}")
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    import sys
    
    # 1. 优先检查代码配置
    if RUN_MODE != 0:
        if RUN_MODE == 1:
            run_serial()
        elif RUN_MODE == 2:
            run_file_concurrent()
        elif RUN_MODE == 3:
            run_case_concurrent()
        elif RUN_MODE == 4:
            print("\n🚀 开始全部执行...")
            run_serial()
            run_file_concurrent()
            run_case_concurrent()
            print("\n✅ 全部执行完成！")
        else:
            print(f"❌ 无效的运行模式配置: {RUN_MODE}")
            
    # 2. 其次检查命令行参数
    elif len(sys.argv) > 1:
        # 支持命令行参数直接执行
        mode = sys.argv[1]
        
        if mode == 'serial' or mode == '1':
            run_serial()
        elif mode == 'file' or mode == '2':
            run_file_concurrent()
        elif mode == 'case' or mode == '3':
            run_case_concurrent()
        elif mode == 'all' or mode == '4':
            print("\n🚀 开始全部执行...")
            run_serial()
            run_file_concurrent()
            run_case_concurrent()
            print("\n✅ 全部执行完成！")
        else:
            print(f"❌ 未知模式: {mode}")
            print("用法: python run.py [serial|file|case|all]")
            
    # 3. 最后回退到交互式菜单
    else:
        main()
