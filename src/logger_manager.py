#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
日志管理模块
提供结构化日志记录、JSON格式存储和日志轮转功能
"""

import os
import json
import logging
import logging.handlers
from typing import Dict, Any, Optional
from datetime import datetime
from pathlib import Path
import colorlog

from .config_manager import config_manager


class JSONFormatter(logging.Formatter):
    """JSON格式日志格式化器"""
    
    def format(self, record: logging.LogRecord) -> str:
        """
        格式化日志记录为JSON格式
        
        Args:
            record: 日志记录
            
        Returns:
            JSON格式的日志字符串
        """
        log_entry = {
            'timestamp': datetime.fromtimestamp(record.created).isoformat(),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno
        }
        
        # 添加异常信息
        if record.exc_info:
            log_entry['exception'] = self.formatException(record.exc_info)
        
        # 添加自定义字段
        if hasattr(record, 'extra_data'):
            log_entry['extra'] = record.extra_data
        
        # 添加监控相关字段
        if hasattr(record, 'monitor_type'):
            log_entry['monitor_type'] = record.monitor_type
        
        if hasattr(record, 'severity'):
            log_entry['severity'] = record.severity
        
        if hasattr(record, 'component'):
            log_entry['component'] = record.component
        
        return json.dumps(log_entry, ensure_ascii=False)


class MonitorLoggerManager:
    """监控日志管理器"""
    
    def __init__(self):
        """初始化日志管理器"""
        self.log_dir = config_manager.get('logging.log_dir', '/var/log/system_monitor')
        self.log_file = config_manager.get('logging.log_file', 'monitor.log')
        self.json_log_file = config_manager.get('logging.json_log_file', 'monitor.json')
        self.log_level = config_manager.get('logging.log_level', 'INFO')
        self.max_file_size = config_manager.get('logging.max_file_size', '10MB')
        self.backup_count = config_manager.get('logging.backup_count', 5)
        
        self._setup_logging()
    
    def _setup_logging(self) -> None:
        """设置日志系统"""
        # 创建日志目录
        Path(self.log_dir).mkdir(parents=True, exist_ok=True)
        
        # 设置根日志级别
        logging.getLogger().setLevel(getattr(logging, self.log_level.upper()))
        
        # 清除现有的处理器
        root_logger = logging.getLogger()
        for handler in root_logger.handlers[:]:
            root_logger.removeHandler(handler)
        
        # 设置控制台日志处理器（彩色输出）
        console_handler = colorlog.StreamHandler()
        console_formatter = colorlog.ColoredFormatter(
            '%(log_color)s%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S',
            log_colors={
                'DEBUG': 'cyan',
                'INFO': 'green',
                'WARNING': 'yellow',
                'ERROR': 'red',
                'CRITICAL': 'red,bg_white',
            }
        )
        console_handler.setFormatter(console_formatter)
        console_handler.setLevel(getattr(logging, self.log_level.upper()))
        
        # 设置文件日志处理器（普通格式）
        file_handler = logging.handlers.RotatingFileHandler(
            filename=os.path.join(self.log_dir, self.log_file),
            maxBytes=self._parse_file_size(self.max_file_size),
            backupCount=self.backup_count,
            encoding='utf-8'
        )
        file_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(file_formatter)
        file_handler.setLevel(getattr(logging, self.log_level.upper()))
        
        # 设置JSON日志处理器
        json_handler = logging.handlers.RotatingFileHandler(
            filename=os.path.join(self.log_dir, self.json_log_file),
            maxBytes=self._parse_file_size(self.max_file_size),
            backupCount=self.backup_count,
            encoding='utf-8'
        )
        json_handler.setFormatter(JSONFormatter())
        json_handler.setLevel(getattr(logging, self.log_level.upper()))
        
        # 添加处理器到根日志器
        root_logger.addHandler(console_handler)
        root_logger.addHandler(file_handler)
        root_logger.addHandler(json_handler)
        
        # 设置第三方库的日志级别
        logging.getLogger('urllib3').setLevel(logging.WARNING)
        logging.getLogger('requests').setLevel(logging.WARNING)
    
    def _parse_file_size(self, size_str: str) -> int:
        """
        解析文件大小字符串
        
        Args:
            size_str: 大小字符串，如 "10MB", "1GB"
            
        Returns:
            字节数
        """
        size_str = size_str.upper()
        
        if size_str.endswith('KB'):
            return int(size_str[:-2]) * 1024
        elif size_str.endswith('MB'):
            return int(size_str[:-2]) * 1024 * 1024
        elif size_str.endswith('GB'):
            return int(size_str[:-2]) * 1024 * 1024 * 1024
        else:
            return int(size_str)
    
    def get_logger(self, name: str) -> logging.Logger:
        """
        获取指定名称的日志器
        
        Args:
            name: 日志器名称
            
        Returns:
            日志器实例
        """
        return logging.getLogger(name)
    
    def log_system_metrics(self, metrics: Dict[str, Any]) -> None:
        """
        记录系统指标
        
        Args:
            metrics: 系统指标数据
        """
        logger = self.get_logger('system_monitor.metrics')
        
        # 创建带有额外数据的日志记录
        extra_data = {
            'monitor_type': 'system_metrics',
            'component': 'system',
            'metrics': metrics
        }
        
        logger.info(
            f"系统指标 - CPU: {metrics.get('cpu_percent', 0):.1f}%, "
            f"内存: {metrics.get('memory_percent', 0):.1f}%, "
            f"负载: {metrics.get('load_1min', 0):.2f}",
            extra={'extra_data': extra_data, 'monitor_type': 'system_metrics', 'component': 'system'}
        )
    
    def log_inno_metrics(self, metrics: Dict[str, Any]) -> None:
        """
        记录InnoSmartEndo指标
        
        Args:
            metrics: InnoSmartEndo指标数据
        """
        logger = self.get_logger('system_monitor.inno')
        
        extra_data = {
            'monitor_type': 'inno_metrics',
            'component': 'inno_detector',
            'metrics': metrics
        }
        
        status = "运行" if metrics.get('service_active', False) else "停止"
        logger.info(
            f"InnoSmartEndo状态 - 服务: {status}, "
            f"CPU: {metrics.get('cpu_percent', 0):.1f}%, "
            f"内存: {metrics.get('memory_mb', 0):.1f}MB",
            extra={'extra_data': extra_data, 'monitor_type': 'inno_metrics', 'component': 'inno_detector'}
        )
    
    def log_anomaly(self, anomaly: Dict[str, Any]) -> None:
        """
        记录异常情况
        
        Args:
            anomaly: 异常信息
        """
        logger = self.get_logger('system_monitor.anomaly')
        
        severity = anomaly.get('severity', 'info')
        anomaly_type = anomaly.get('type', 'unknown')
        message = anomaly.get('message', '未知异常')
        
        extra_data = {
            'monitor_type': 'anomaly',
            'component': anomaly.get('component', 'unknown'),
            'anomaly_type': anomaly_type,
            'anomaly_data': anomaly
        }
        
        # 根据严重程度选择日志级别
        if severity == 'critical':
            logger.critical(
                f"严重异常 [{anomaly_type}]: {message}",
                extra={'extra_data': extra_data, 'monitor_type': 'anomaly', 'severity': severity}
            )
        elif severity == 'warning':
            logger.warning(
                f"警告 [{anomaly_type}]: {message}",
                extra={'extra_data': extra_data, 'monitor_type': 'anomaly', 'severity': severity}
            )
        else:
            logger.info(
                f"信息 [{anomaly_type}]: {message}",
                extra={'extra_data': extra_data, 'monitor_type': 'anomaly', 'severity': severity}
            )
    
    def log_alert(self, alert: Dict[str, Any]) -> None:
        """
        记录告警信息
        
        Args:
            alert: 告警信息
        """
        logger = self.get_logger('system_monitor.alert')
        
        severity = alert.get('severity', 'info')
        alert_type = alert.get('type', 'unknown')
        message = alert.get('message', '未知告警')
        
        extra_data = {
            'monitor_type': 'alert',
            'component': alert.get('component', 'unknown'),
            'alert_type': alert_type,
            'alert_data': alert
        }
        
        logger.error(
            f"告警 [{alert_type}]: {message}",
            extra={'extra_data': extra_data, 'monitor_type': 'alert', 'severity': severity}
        )
    
    def cleanup_old_logs(self) -> None:
        """清理过期的日志文件"""
        logger = self.get_logger('system_monitor.cleanup')
        
        try:
            log_days = config_manager.get('retention.log_days', 30)
            cutoff_time = datetime.now().timestamp() - (log_days * 24 * 3600)
            
            log_dir_path = Path(self.log_dir)
            if not log_dir_path.exists():
                return
            
            deleted_count = 0
            for log_file in log_dir_path.glob('*.log*'):
                if log_file.stat().st_mtime < cutoff_time:
                    try:
                        log_file.unlink()
                        deleted_count += 1
                        logger.debug(f"删除过期日志文件: {log_file}")
                    except Exception as e:
                        logger.warning(f"删除日志文件失败 {log_file}: {e}")
            
            if deleted_count > 0:
                logger.info(f"清理完成，删除了 {deleted_count} 个过期日志文件")
            
        except Exception as e:
            logger.error(f"日志清理失败: {e}")
    
    def get_log_stats(self) -> Dict[str, Any]:
        """
        获取日志统计信息
        
        Returns:
            日志统计信息
        """
        stats = {
            'log_dir': self.log_dir,
            'log_files': [],
            'total_size_mb': 0
        }
        
        try:
            log_dir_path = Path(self.log_dir)
            if log_dir_path.exists():
                for log_file in log_dir_path.glob('*.log*'):
                    file_stats = log_file.stat()
                    file_info = {
                        'name': log_file.name,
                        'size_mb': file_stats.st_size / (1024 * 1024),
                        'modified': datetime.fromtimestamp(file_stats.st_mtime).isoformat()
                    }
                    stats['log_files'].append(file_info)
                    stats['total_size_mb'] += file_info['size_mb']
        
        except Exception as e:
            logging.error(f"获取日志统计失败: {e}")
        
        return stats


# 全局日志管理器实例
logger_manager = MonitorLoggerManager()
