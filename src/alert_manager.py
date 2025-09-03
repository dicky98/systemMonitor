#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
告警管理模块
提供实时告警系统，支持不同严重级别的通知和多种告警方式
"""

import os
import time
import json
import smtplib
import requests
import subprocess
import logging
from typing import Dict, List, Any, Optional, Set
from datetime import datetime, timedelta
from email.mime.text import MimeText
from email.mime.multipart import MimeMultipart
from collections import defaultdict

from .config_manager import config_manager
from .logger_manager import logger_manager


class AlertSuppressor:
    """告警抑制器"""
    
    def __init__(self):
        """初始化告警抑制器"""
        self.alert_history: Dict[str, List[datetime]] = defaultdict(list)
        self.last_alert_time: Dict[str, datetime] = {}
        
    def should_suppress_alert(self, alert_key: str) -> bool:
        """
        检查是否应该抑制告警
        
        Args:
            alert_key: 告警唯一标识
            
        Returns:
            是否应该抑制
        """
        now = datetime.now()
        
        # 检查重复告警抑制
        duplicate_interval = config_manager.get('alerts.suppression.duplicate_interval', 300)
        if alert_key in self.last_alert_time:
            time_since_last = (now - self.last_alert_time[alert_key]).total_seconds()
            if time_since_last < duplicate_interval:
                return True
        
        # 检查每小时告警数量限制
        max_alerts_per_hour = config_manager.get('alerts.suppression.max_alerts_per_hour', 20)
        one_hour_ago = now - timedelta(hours=1)
        
        # 清理过期的告警记录
        self.alert_history[alert_key] = [
            alert_time for alert_time in self.alert_history[alert_key]
            if alert_time > one_hour_ago
        ]
        
        if len(self.alert_history[alert_key]) >= max_alerts_per_hour:
            return True
        
        # 记录本次告警
        self.alert_history[alert_key].append(now)
        self.last_alert_time[alert_key] = now
        
        return False


class AlertManager:
    """告警管理器"""
    
    def __init__(self):
        """初始化告警管理器"""
        self.logger = logging.getLogger(__name__)
        self.suppressor = AlertSuppressor()
        self.enabled = config_manager.get('alerts.enabled', True)
        self.alert_methods = config_manager.get('alerts.methods', ['log'])
        
    def send_alert(self, alert: Dict[str, Any]) -> None:
        """
        发送告警
        
        Args:
            alert: 告警信息
        """
        if not self.enabled:
            return
        
        # 生成告警唯一标识
        alert_key = self._generate_alert_key(alert)
        
        # 检查是否应该抑制告警
        if self.suppressor.should_suppress_alert(alert_key):
            self.logger.debug(f"告警被抑制: {alert_key}")
            return
        
        # 记录告警到日志
        logger_manager.log_alert(alert)
        
        # 根据配置的方法发送告警
        for method in self.alert_methods:
            try:
                if method == 'log':
                    self._send_log_alert(alert)
                elif method == 'syslog':
                    self._send_syslog_alert(alert)
                elif method == 'email':
                    self._send_email_alert(alert)
                elif method == 'webhook':
                    self._send_webhook_alert(alert)
                else:
                    self.logger.warning(f"未知的告警方法: {method}")
                    
            except Exception as e:
                self.logger.error(f"发送告警失败 [{method}]: {e}")
    
    def _generate_alert_key(self, alert: Dict[str, Any]) -> str:
        """
        生成告警唯一标识
        
        Args:
            alert: 告警信息
            
        Returns:
            告警唯一标识
        """
        alert_type = alert.get('type', 'unknown')
        component = alert.get('component', 'unknown')
        severity = alert.get('severity', 'info')
        
        return f"{component}:{alert_type}:{severity}"
    
    def _send_log_alert(self, alert: Dict[str, Any]) -> None:
        """
        发送日志告警
        
        Args:
            alert: 告警信息
        """
        severity = alert.get('severity', 'info')
        message = alert.get('message', '未知告警')
        
        if severity == 'critical':
            self.logger.critical(f"🚨 严重告警: {message}")
        elif severity == 'warning':
            self.logger.warning(f"⚠️  警告告警: {message}")
        else:
            self.logger.info(f"ℹ️  信息告警: {message}")
    
    def _send_syslog_alert(self, alert: Dict[str, Any]) -> None:
        """
        发送系统日志告警
        
        Args:
            alert: 告警信息
        """
        try:
            severity = alert.get('severity', 'info')
            message = alert.get('message', '未知告警')
            component = alert.get('component', 'system_monitor')
            
            # 构造syslog消息
            syslog_message = f"[{component}] {severity.upper()}: {message}"
            
            # 使用logger命令发送到syslog
            subprocess.run(
                ['logger', '-t', 'system_monitor', syslog_message],
                check=True,
                timeout=10
            )
            
        except Exception as e:
            self.logger.error(f"发送syslog告警失败: {e}")
    
    def _send_email_alert(self, alert: Dict[str, Any]) -> None:
        """
        发送邮件告警
        
        Args:
            alert: 告警信息
        """
        try:
            # 获取邮件配置
            email_config = config_manager.get('alerts.email', {})
            smtp_server = email_config.get('smtp_server', 'localhost')
            smtp_port = email_config.get('smtp_port', 587)
            username = email_config.get('username', '')
            password = email_config.get('password', '')
            from_addr = email_config.get('from_addr', 'monitor@localhost')
            to_addrs = email_config.get('to_addrs', [])
            
            if not to_addrs:
                self.logger.warning("邮件告警配置中没有收件人地址")
                return
            
            # 构造邮件内容
            severity = alert.get('severity', 'info')
            message = alert.get('message', '未知告警')
            component = alert.get('component', 'unknown')
            timestamp = alert.get('timestamp', datetime.now().isoformat())
            
            subject = f"[系统监控] {severity.upper()} - {component}"
            
            # 创建邮件
            msg = MimeMultipart()
            msg['From'] = from_addr
            msg['To'] = ', '.join(to_addrs)
            msg['Subject'] = subject
            
            # 邮件正文
            body = f"""
系统监控告警通知

时间: {timestamp}
组件: {component}
严重级别: {severity.upper()}
消息: {message}

详细信息:
{json.dumps(alert, indent=2, ensure_ascii=False)}

---
此邮件由系统监控程序自动发送
"""
            
            msg.attach(MimeText(body, 'plain', 'utf-8'))
            
            # 发送邮件
            with smtplib.SMTP(smtp_server, smtp_port) as server:
                if username and password:
                    server.starttls()
                    server.login(username, password)
                
                server.send_message(msg)
            
            self.logger.info(f"邮件告警发送成功: {subject}")
            
        except Exception as e:
            self.logger.error(f"发送邮件告警失败: {e}")
    
    def _send_webhook_alert(self, alert: Dict[str, Any]) -> None:
        """
        发送Webhook告警
        
        Args:
            alert: 告警信息
        """
        try:
            # 获取Webhook配置
            webhook_config = config_manager.get('alerts.webhook', {})
            url = webhook_config.get('url', '')
            timeout = webhook_config.get('timeout', 10)
            
            if not url:
                self.logger.warning("Webhook告警配置中没有URL")
                return
            
            # 构造请求数据
            payload = {
                'timestamp': datetime.now().isoformat(),
                'source': 'system_monitor',
                'alert': alert
            }
            
            # 发送HTTP请求
            response = requests.post(
                url,
                json=payload,
                timeout=timeout,
                headers={'Content-Type': 'application/json'}
            )
            
            response.raise_for_status()
            
            self.logger.info(f"Webhook告警发送成功: {url}")
            
        except Exception as e:
            self.logger.error(f"发送Webhook告警失败: {e}")
    
    def send_system_alert(self, anomaly: Dict[str, Any], metrics: Dict[str, Any]) -> None:
        """
        发送系统异常告警
        
        Args:
            anomaly: 异常信息
            metrics: 系统指标
        """
        alert = {
            'type': anomaly.get('type', 'system_anomaly'),
            'severity': anomaly.get('severity', 'warning'),
            'component': 'system',
            'message': anomaly.get('message', '系统异常'),
            'timestamp': datetime.now().isoformat(),
            'anomaly_data': anomaly,
            'system_metrics': {
                'cpu_percent': metrics.get('cpu_percent', 0),
                'memory_percent': metrics.get('memory_percent', 0),
                'load_average': metrics.get('load_average', (0, 0, 0))
            }
        }
        
        self.send_alert(alert)
    
    def send_inno_alert(self, anomaly: Dict[str, Any], metrics: Dict[str, Any]) -> None:
        """
        发送InnoSmartEndo异常告警
        
        Args:
            anomaly: 异常信息
            metrics: 应用指标
        """
        alert = {
            'type': anomaly.get('type', 'inno_anomaly'),
            'severity': anomaly.get('severity', 'warning'),
            'component': 'inno_detector',
            'message': anomaly.get('message', 'InnoSmartEndo异常'),
            'timestamp': datetime.now().isoformat(),
            'anomaly_data': anomaly,
            'inno_metrics': {
                'service_active': metrics.get('service_active', False),
                'cpu_percent': metrics.get('cpu_percent', 0),
                'memory_mb': metrics.get('memory_mb', 0),
                'restart_count': metrics.get('restart_count', 0)
            }
        }
        
        self.send_alert(alert)
    
    def send_summary_report(self, summary: Dict[str, Any]) -> None:
        """
        发送定期摘要报告
        
        Args:
            summary: 摘要信息
        """
        alert = {
            'type': 'summary_report',
            'severity': 'info',
            'component': 'system_monitor',
            'message': '系统监控定期摘要报告',
            'timestamp': datetime.now().isoformat(),
            'summary_data': summary
        }
        
        # 摘要报告只发送到日志和邮件
        original_methods = self.alert_methods
        self.alert_methods = ['log', 'email']
        
        try:
            self.send_alert(alert)
        finally:
            self.alert_methods = original_methods
    
    def test_alert_methods(self) -> Dict[str, bool]:
        """
        测试所有配置的告警方法
        
        Returns:
            测试结果字典
        """
        test_results = {}
        
        test_alert = {
            'type': 'test_alert',
            'severity': 'info',
            'component': 'system_monitor',
            'message': '这是一个测试告警',
            'timestamp': datetime.now().isoformat()
        }
        
        for method in self.alert_methods:
            try:
                if method == 'log':
                    self._send_log_alert(test_alert)
                    test_results[method] = True
                elif method == 'syslog':
                    self._send_syslog_alert(test_alert)
                    test_results[method] = True
                elif method == 'email':
                    self._send_email_alert(test_alert)
                    test_results[method] = True
                elif method == 'webhook':
                    self._send_webhook_alert(test_alert)
                    test_results[method] = True
                else:
                    test_results[method] = False
                    
            except Exception as e:
                self.logger.error(f"测试告警方法失败 [{method}]: {e}")
                test_results[method] = False
        
        return test_results

    def get_alert_stats(self) -> Dict[str, Any]:
        """
        获取告警统计信息

        Returns:
            告警统计信息
        """
        stats = {
            'enabled': self.enabled,
            'methods': self.alert_methods,
            'suppression_stats': {}
        }

        # 统计抑制器中的告警数量
        for alert_key, alert_times in self.suppressor.alert_history.items():
            stats['suppression_stats'][alert_key] = len(alert_times)

        return stats


# 全局告警管理器实例
alert_manager = AlertManager()
