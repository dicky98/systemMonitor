#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
系统监控程序测试脚本
用于验证监控程序的各个组件是否正常工作
"""

import os
import sys
import time
import json
from datetime import datetime

# 添加src目录到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

def test_imports():
    """测试模块导入"""
    print("🔍 测试模块导入...")
    
    try:
        from src.config_manager import config_manager
        from src.logger_manager import logger_manager
        from src.system_monitor import SystemMonitor
        from src.inno_monitor import InnoSmartEndoMonitor
        from src.alert_manager import alert_manager
        print("✅ 所有模块导入成功")
        return True
    except ImportError as e:
        print(f"❌ 模块导入失败: {e}")
        return False

def test_config():
    """测试配置管理"""
    print("\n🔍 测试配置管理...")
    
    try:
        from src.config_manager import config_manager
        
        # 测试配置加载
        system_interval = config_manager.get('monitoring.system_check_interval', 30)
        print(f"✅ 配置加载成功，系统检查间隔: {system_interval}秒")
        
        # 测试配置验证
        is_valid = config_manager.validate_config()
        if is_valid:
            print("✅ 配置验证通过")
        else:
            print("⚠️  配置验证失败")
        
        return True
    except Exception as e:
        print(f"❌ 配置测试失败: {e}")
        return False

def test_system_monitor():
    """测试系统监控"""
    print("\n🔍 测试系统监控...")
    
    try:
        from src.system_monitor import SystemMonitor
        
        monitor = SystemMonitor()
        
        # 测试CPU监控
        cpu_metrics = monitor.get_cpu_metrics()
        print(f"✅ CPU监控: {cpu_metrics.get('cpu_percent', 0):.1f}%")
        
        # 测试内存监控
        memory_metrics = monitor.get_memory_metrics()
        print(f"✅ 内存监控: {memory_metrics.get('memory_percent', 0):.1f}%")
        
        # 测试磁盘监控
        disk_metrics = monitor.get_disk_metrics()
        print(f"✅ 磁盘监控: 监控了{len(disk_metrics)}个路径")
        
        # 测试网络监控
        network_metrics = monitor.get_network_metrics()
        connectivity = network_metrics.get('connectivity', {})
        print(f"✅ 网络监控: 测试了{len(connectivity)}个主机")
        
        # 测试完整指标获取
        all_metrics = monitor.get_all_metrics()
        print(f"✅ 完整指标获取成功，时间戳: {all_metrics.timestamp}")
        
        return True
    except Exception as e:
        print(f"❌ 系统监控测试失败: {e}")
        return False

def test_inno_monitor():
    """测试InnoSmartEndo监控"""
    print("\n🔍 测试InnoSmartEndo监控...")
    
    try:
        from src.inno_monitor import InnoSmartEndoMonitor
        
        monitor = InnoSmartEndoMonitor()
        
        # 测试服务状态获取
        service_status = monitor.get_service_status()
        service_name = service_status.get('service_name', 'unknown')
        is_active = service_status.get('active', False)
        print(f"✅ 服务状态: {service_name} - {'运行中' if is_active else '未运行'}")
        
        # 测试进程监控
        process_metrics = monitor.get_process_metrics()
        process_found = process_metrics.get('found', False)
        print(f"✅ 进程监控: {'找到进程' if process_found else '未找到进程'}")
        
        # 测试日志检查
        log_errors = monitor.check_log_errors()
        print(f"✅ 日志检查: 发现{len(log_errors)}个错误")
        
        # 测试完整指标获取
        all_metrics = monitor.get_all_metrics()
        print(f"✅ 完整指标获取成功，服务状态: {all_metrics.service_status}")
        
        return True
    except Exception as e:
        print(f"❌ InnoSmartEndo监控测试失败: {e}")
        return False

def test_logger():
    """测试日志系统"""
    print("\n🔍 测试日志系统...")
    
    try:
        from src.logger_manager import logger_manager
        
        # 测试日志记录
        test_logger = logger_manager.get_logger('test')
        test_logger.info("这是一个测试日志消息")
        print("✅ 日志记录成功")
        
        # 测试系统指标日志
        test_metrics = {
            'cpu_percent': 25.5,
            'memory_percent': 45.2,
            'timestamp': datetime.now().isoformat()
        }
        logger_manager.log_system_metrics(test_metrics)
        print("✅ 系统指标日志记录成功")
        
        # 测试异常日志
        test_anomaly = {
            'type': 'test_anomaly',
            'severity': 'warning',
            'message': '这是一个测试异常',
            'component': 'test'
        }
        logger_manager.log_anomaly(test_anomaly)
        print("✅ 异常日志记录成功")
        
        # 测试日志统计
        log_stats = logger_manager.get_log_stats()
        print(f"✅ 日志统计: 日志目录 {log_stats['log_dir']}")
        
        return True
    except Exception as e:
        print(f"❌ 日志系统测试失败: {e}")
        return False

def test_alerts():
    """测试告警系统"""
    print("\n🔍 测试告警系统...")
    
    try:
        from src.alert_manager import alert_manager
        
        # 测试告警方法
        test_results = alert_manager.test_alert_methods()
        print("✅ 告警方法测试结果:")
        for method, result in test_results.items():
            status = "成功" if result else "失败"
            print(f"   - {method}: {status}")
        
        # 测试告警发送
        test_alert = {
            'type': 'test_alert',
            'severity': 'info',
            'component': 'test',
            'message': '这是一个测试告警',
            'timestamp': datetime.now().isoformat()
        }
        alert_manager.send_alert(test_alert)
        print("✅ 测试告警发送成功")
        
        # 测试告警统计
        alert_stats = alert_manager.get_alert_stats()
        print(f"✅ 告警统计: 启用状态 {alert_stats['enabled']}")
        
        return True
    except Exception as e:
        print(f"❌ 告警系统测试失败: {e}")
        return False

def test_integration():
    """集成测试"""
    print("\n🔍 运行集成测试...")
    
    try:
        from src.system_monitor import SystemMonitor
        from src.inno_monitor import InnoSmartEndoMonitor
        from src.logger_manager import logger_manager
        from src.alert_manager import alert_manager
        
        # 创建监控器实例
        system_monitor = SystemMonitor()
        inno_monitor = InnoSmartEndoMonitor()
        
        print("📊 执行一次完整的监控循环...")
        
        # 获取系统指标
        system_metrics = system_monitor.get_all_metrics()
        print(f"   系统CPU: {system_metrics.cpu_percent:.1f}%")
        print(f"   系统内存: {system_metrics.memory_percent:.1f}%")
        
        # 获取InnoSmartEndo指标
        inno_metrics = inno_monitor.get_all_metrics()
        print(f"   服务状态: {inno_metrics.service_status}")
        print(f"   服务活跃: {inno_metrics.service_active}")
        
        # 记录日志
        logger_manager.log_system_metrics({
            'cpu_percent': system_metrics.cpu_percent,
            'memory_percent': system_metrics.memory_percent,
            'timestamp': datetime.now().isoformat()
        })
        
        logger_manager.log_inno_metrics({
            'service_active': inno_metrics.service_active,
            'service_status': inno_metrics.service_status,
            'timestamp': datetime.now().isoformat()
        })
        
        print("✅ 集成测试完成")
        return True
        
    except Exception as e:
        print(f"❌ 集成测试失败: {e}")
        return False

def main():
    """主测试函数"""
    print("🚀 系统监控程序测试开始")
    print("=" * 50)
    
    tests = [
        ("模块导入", test_imports),
        ("配置管理", test_config),
        ("系统监控", test_system_monitor),
        ("InnoSmartEndo监控", test_inno_monitor),
        ("日志系统", test_logger),
        ("告警系统", test_alerts),
        ("集成测试", test_integration)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        try:
            if test_func():
                passed += 1
        except Exception as e:
            print(f"❌ {test_name}测试异常: {e}")
    
    print("\n" + "=" * 50)
    print(f"📋 测试结果: {passed}/{total} 通过")
    
    if passed == total:
        print("🎉 所有测试通过！系统监控程序工作正常。")
        return 0
    else:
        print("⚠️  部分测试失败，请检查配置和依赖。")
        return 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
