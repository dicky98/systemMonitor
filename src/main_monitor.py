#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
主监控程序
整合系统监控、InnoSmartEndo监控、日志管理和告警功能
"""

import os
import sys
import time
import signal
import threading
import schedule
import logging
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
from pathlib import Path

# 添加src目录到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.config_manager import config_manager
from src.logger_manager import logger_manager
from src.system_monitor import SystemMonitor
from src.inno_monitor import InnoSmartEndoMonitor
from src.alert_manager import alert_manager


class SystemMonitorService:
    """系统监控服务主类"""
    
    def __init__(self):
        """初始化监控服务"""
        self.logger = logging.getLogger(__name__)
        self.running = False
        self.system_monitor = SystemMonitor()
        self.inno_monitor = InnoSmartEndoMonitor()
        
        # 监控间隔配置
        self.system_check_interval = config_manager.get('monitoring.system_check_interval', 30)
        self.service_check_interval = config_manager.get('monitoring.service_check_interval', 10)
        self.log_check_interval = config_manager.get('monitoring.log_check_interval', 60)
        
        # 统计信息
        self.stats = {
            'start_time': None,
            'system_checks': 0,
            'service_checks': 0,
            'anomalies_detected': 0,
            'alerts_sent': 0,
            'last_system_check': None,
            'last_service_check': None
        }
        
        # 设置信号处理
        signal.signal(signal.SIGTERM, self._signal_handler)
        signal.signal(signal.SIGINT, self._signal_handler)
    
    def _signal_handler(self, signum: int, frame) -> None:
        """
        信号处理器
        
        Args:
            signum: 信号编号
            frame: 帧对象
        """
        self.logger.info(f"收到信号 {signum}，准备停止监控服务...")
        self.stop()
    
    def start(self) -> None:
        """启动监控服务"""
        try:
            self.logger.info("启动系统监控服务...")
            self.running = True
            self.stats['start_time'] = datetime.now()
            
            # 验证配置
            if not config_manager.validate_config():
                self.logger.error("配置验证失败，服务启动中止")
                return
            
            # 测试告警方法
            self.logger.info("测试告警方法...")
            test_results = alert_manager.test_alert_methods()
            for method, result in test_results.items():
                status = "成功" if result else "失败"
                self.logger.info(f"告警方法测试 [{method}]: {status}")
            
            # 设置定时任务
            self._setup_scheduled_tasks()
            
            # 发送启动通知
            self._send_startup_notification()
            
            # 主监控循环
            self._run_monitoring_loop()
            
        except Exception as e:
            self.logger.error(f"监控服务启动失败: {e}")
            raise
    
    def stop(self) -> None:
        """停止监控服务"""
        self.logger.info("停止系统监控服务...")
        self.running = False
        
        # 发送停止通知
        self._send_shutdown_notification()
    
    def _setup_scheduled_tasks(self) -> None:
        """设置定时任务"""
        # 系统资源检查
        schedule.every(self.system_check_interval).seconds.do(self._check_system_resources)
        
        # InnoSmartEndo服务检查
        schedule.every(self.service_check_interval).seconds.do(self._check_inno_service)
        
        # 日志清理任务（每天执行一次）
        schedule.every().day.at("02:00").do(self._cleanup_logs)
        
        # 定期摘要报告（每小时执行一次）
        schedule.every().hour.do(self._send_hourly_summary)
        
        self.logger.info("定时任务设置完成")
    
    def _run_monitoring_loop(self) -> None:
        """运行主监控循环"""
        self.logger.info("进入主监控循环...")
        
        while self.running:
            try:
                # 执行定时任务
                schedule.run_pending()
                
                # 短暂休眠
                time.sleep(1)
                
            except KeyboardInterrupt:
                self.logger.info("收到键盘中断，停止监控...")
                break
            except Exception as e:
                self.logger.error(f"监控循环异常: {e}")
                time.sleep(5)  # 异常后等待5秒再继续
    
    def _check_system_resources(self) -> None:
        """检查系统资源"""
        try:
            self.logger.debug("开始系统资源检查...")
            
            # 获取系统指标
            metrics = self.system_monitor.get_all_metrics()
            
            # 记录指标到日志
            metrics_dict = {
                'cpu_percent': metrics.cpu_percent,
                'memory_percent': metrics.memory_percent,
                'memory_used_gb': metrics.memory_used_gb,
                'memory_total_gb': metrics.memory_total_gb,
                'disk_usage': metrics.disk_usage,
                'network_status': metrics.network_status,
                'load_average': metrics.load_average,
                'uptime_seconds': metrics.uptime_seconds
            }
            
            logger_manager.log_system_metrics(metrics_dict)
            
            # 检查异常情况
            anomalies = self._detect_system_anomalies(metrics)
            
            for anomaly in anomalies:
                self.stats['anomalies_detected'] += 1
                logger_manager.log_anomaly(anomaly)
                alert_manager.send_system_alert(anomaly, metrics_dict)
                self.stats['alerts_sent'] += 1
            
            # 更新统计信息
            self.stats['system_checks'] += 1
            self.stats['last_system_check'] = datetime.now()
            
        except Exception as e:
            self.logger.error(f"系统资源检查失败: {e}")
    
    def _check_inno_service(self) -> None:
        """检查InnoSmartEndo服务"""
        try:
            self.logger.debug("开始InnoSmartEndo服务检查...")
            
            # 获取服务指标
            metrics = self.inno_monitor.get_all_metrics()
            
            # 记录指标到日志
            metrics_dict = {
                'service_status': metrics.service_status,
                'service_active': metrics.service_active,
                'service_enabled': metrics.service_enabled,
                'process_pid': metrics.process_pid,
                'process_status': metrics.process_status,
                'cpu_percent': metrics.cpu_percent,
                'memory_mb': metrics.memory_mb,
                'memory_percent': metrics.memory_percent,
                'restart_count': metrics.restart_count,
                'uptime_seconds': metrics.uptime_seconds,
                'log_errors_count': len(metrics.log_errors)
            }
            
            logger_manager.log_inno_metrics(metrics_dict)
            
            # 检查异常情况
            anomalies = self.inno_monitor.check_service_anomalies(metrics)
            
            for anomaly in anomalies:
                anomaly['component'] = 'inno_detector'
                self.stats['anomalies_detected'] += 1
                logger_manager.log_anomaly(anomaly)
                alert_manager.send_inno_alert(anomaly, metrics_dict)
                self.stats['alerts_sent'] += 1
            
            # 处理日志错误
            if metrics.log_errors:
                for log_error in metrics.log_errors:
                    if log_error['severity'] in ['critical', 'error']:
                        anomaly = {
                            'type': 'log_error',
                            'severity': log_error['severity'],
                            'component': 'inno_detector',
                            'message': f"日志错误: {log_error['message'][:100]}...",
                            'log_file': log_error['log_file'],
                            'line_number': log_error['line_number']
                        }
                        logger_manager.log_anomaly(anomaly)
            
            # 更新统计信息
            self.stats['service_checks'] += 1
            self.stats['last_service_check'] = datetime.now()
            
        except Exception as e:
            self.logger.error(f"InnoSmartEndo服务检查失败: {e}")
    
    def _detect_system_anomalies(self, metrics) -> list:
        """
        检测系统异常
        
        Args:
            metrics: 系统指标
            
        Returns:
            异常列表
        """
        anomalies = []
        
        # 检查CPU使用率
        cpu_warning = config_manager.get('thresholds.cpu.warning', 70)
        cpu_critical = config_manager.get('thresholds.cpu.critical', 85)
        
        if metrics.cpu_percent >= cpu_critical:
            anomalies.append({
                'type': 'high_cpu_usage',
                'severity': 'critical',
                'component': 'system',
                'message': f'CPU使用率严重过高: {metrics.cpu_percent:.1f}%',
                'cpu_percent': metrics.cpu_percent,
                'threshold': cpu_critical
            })
        elif metrics.cpu_percent >= cpu_warning:
            anomalies.append({
                'type': 'high_cpu_usage',
                'severity': 'warning',
                'component': 'system',
                'message': f'CPU使用率过高: {metrics.cpu_percent:.1f}%',
                'cpu_percent': metrics.cpu_percent,
                'threshold': cpu_warning
            })
        
        # 检查内存使用率
        memory_warning = config_manager.get('thresholds.memory.warning', 75)
        memory_critical = config_manager.get('thresholds.memory.critical', 90)
        
        if metrics.memory_percent >= memory_critical:
            anomalies.append({
                'type': 'high_memory_usage',
                'severity': 'critical',
                'component': 'system',
                'message': f'内存使用率严重过高: {metrics.memory_percent:.1f}%',
                'memory_percent': metrics.memory_percent,
                'threshold': memory_critical
            })
        elif metrics.memory_percent >= memory_warning:
            anomalies.append({
                'type': 'high_memory_usage',
                'severity': 'warning',
                'component': 'system',
                'message': f'内存使用率过高: {metrics.memory_percent:.1f}%',
                'memory_percent': metrics.memory_percent,
                'threshold': memory_warning
            })
        
        # 检查磁盘使用率
        disk_warning = config_manager.get('thresholds.disk.warning', 80)
        disk_critical = config_manager.get('thresholds.disk.critical', 95)
        
        for path, disk_info in metrics.disk_usage.items():
            if isinstance(disk_info, dict) and 'percent' in disk_info:
                disk_percent = disk_info['percent']
                
                if disk_percent >= disk_critical:
                    anomalies.append({
                        'type': 'high_disk_usage',
                        'severity': 'critical',
                        'component': 'system',
                        'message': f'磁盘使用率严重过高 [{path}]: {disk_percent:.1f}%',
                        'disk_path': path,
                        'disk_percent': disk_percent,
                        'threshold': disk_critical
                    })
                elif disk_percent >= disk_warning:
                    anomalies.append({
                        'type': 'high_disk_usage',
                        'severity': 'warning',
                        'component': 'system',
                        'message': f'磁盘使用率过高 [{path}]: {disk_percent:.1f}%',
                        'disk_path': path,
                        'disk_percent': disk_percent,
                        'threshold': disk_warning
                    })
        
        # 检查网络连接
        for host, status in metrics.network_status.items():
            if not status:
                anomalies.append({
                    'type': 'network_connectivity_issue',
                    'severity': 'warning',
                    'component': 'system',
                    'message': f'网络连接失败: {host}',
                    'target_host': host
                })
        
        # 检查CPU持续高使用率
        sustained_cpu_anomaly = self.system_monitor.check_cpu_sustained_high_usage()
        if sustained_cpu_anomaly:
            sustained_cpu_anomaly['component'] = 'system'
            anomalies.append(sustained_cpu_anomaly)
        
        return anomalies

    def _cleanup_logs(self) -> None:
        """清理过期日志"""
        try:
            self.logger.info("开始清理过期日志...")
            logger_manager.cleanup_old_logs()
            self.logger.info("日志清理完成")
        except Exception as e:
            self.logger.error(f"日志清理失败: {e}")

    def _send_hourly_summary(self) -> None:
        """发送每小时摘要报告"""
        try:
            summary = self._generate_summary_report()
            alert_manager.send_summary_report(summary)
            self.logger.info("每小时摘要报告已发送")
        except Exception as e:
            self.logger.error(f"发送摘要报告失败: {e}")

    def _generate_summary_report(self) -> Dict[str, Any]:
        """
        生成摘要报告

        Returns:
            摘要报告数据
        """
        now = datetime.now()
        uptime = now - self.stats['start_time'] if self.stats['start_time'] else timedelta(0)

        # 获取当前系统状态
        system_metrics = self.system_monitor.get_all_metrics()
        inno_metrics = self.inno_monitor.get_all_metrics()

        summary = {
            'report_time': now.isoformat(),
            'service_uptime_hours': uptime.total_seconds() / 3600,
            'monitoring_stats': self.stats.copy(),
            'current_system_status': {
                'cpu_percent': system_metrics.cpu_percent,
                'memory_percent': system_metrics.memory_percent,
                'load_average': system_metrics.load_average,
                'uptime_days': system_metrics.uptime_seconds / 86400
            },
            'current_inno_status': {
                'service_active': inno_metrics.service_active,
                'service_status': inno_metrics.service_status,
                'cpu_percent': inno_metrics.cpu_percent,
                'memory_mb': inno_metrics.memory_mb,
                'restart_count': inno_metrics.restart_count,
                'uptime_hours': inno_metrics.uptime_seconds / 3600
            },
            'log_stats': logger_manager.get_log_stats(),
            'alert_stats': alert_manager.get_alert_stats()
        }

        return summary

    def _send_startup_notification(self) -> None:
        """发送启动通知"""
        startup_alert = {
            'type': 'service_startup',
            'severity': 'info',
            'component': 'system_monitor',
            'message': '系统监控服务已启动',
            'timestamp': datetime.now().isoformat(),
            'config_summary': {
                'system_check_interval': self.system_check_interval,
                'service_check_interval': self.service_check_interval,
                'alert_methods': config_manager.get('alerts.methods', []),
                'monitored_service': config_manager.get('inno_smart_endo.service_name', 'inno_detector')
            }
        }

        alert_manager.send_alert(startup_alert)

    def _send_shutdown_notification(self) -> None:
        """发送停止通知"""
        uptime = datetime.now() - self.stats['start_time'] if self.stats['start_time'] else timedelta(0)

        shutdown_alert = {
            'type': 'service_shutdown',
            'severity': 'info',
            'component': 'system_monitor',
            'message': f'系统监控服务已停止 (运行时间: {uptime})',
            'timestamp': datetime.now().isoformat(),
            'final_stats': self.stats.copy()
        }

        alert_manager.send_alert(shutdown_alert)

    def get_status(self) -> Dict[str, Any]:
        """
        获取监控服务状态

        Returns:
            服务状态信息
        """
        return {
            'running': self.running,
            'stats': self.stats.copy(),
            'config_valid': config_manager.validate_config(),
            'alert_methods_status': alert_manager.test_alert_methods()
        }


def main():
    """主函数"""
    try:
        # 检查是否以root权限运行（某些系统监控功能需要）
        if os.geteuid() != 0:
            print("警告: 建议以root权限运行以获得完整的监控功能")

        # 创建并启动监控服务
        monitor_service = SystemMonitorService()
        monitor_service.start()

    except KeyboardInterrupt:
        print("\n收到中断信号，正在停止...")
    except Exception as e:
        print(f"监控服务异常: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
