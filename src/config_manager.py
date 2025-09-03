#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
配置管理模块
负责加载和管理监控程序的配置信息
"""

import os
import yaml
import logging
from typing import Dict, Any, Optional


class ConfigManager:
    """配置管理器类"""
    
    def __init__(self, config_path: str = "config/monitor_config.yaml"):
        """
        初始化配置管理器
        
        Args:
            config_path: 配置文件路径
        """
        self.config_path = config_path
        self.config: Dict[str, Any] = {}
        self.load_config()
    
    def load_config(self) -> None:
        """加载配置文件"""
        try:
            if not os.path.exists(self.config_path):
                raise FileNotFoundError(f"配置文件不存在: {self.config_path}")
            
            with open(self.config_path, 'r', encoding='utf-8') as file:
                self.config = yaml.safe_load(file)
            
            logging.info(f"配置文件加载成功: {self.config_path}")
            
        except Exception as e:
            logging.error(f"配置文件加载失败: {e}")
            self._load_default_config()
    
    def _load_default_config(self) -> None:
        """加载默认配置"""
        self.config = {
            'monitoring': {
                'system_check_interval': 30,
                'service_check_interval': 10,
                'log_check_interval': 60
            },
            'thresholds': {
                'cpu': {'warning': 70, 'critical': 85, 'sustained_duration': 300},
                'memory': {'warning': 75, 'critical': 90},
                'disk': {'warning': 80, 'critical': 95, 'paths': ['/']},
                'network': {'timeout': 5, 'test_hosts': ['8.8.8.8']}
            },
            'inno_smart_endo': {
                'service_name': 'inno_detector',
                'process_name': 'inno_detector',
                'log_paths': ['/var/log/inno_detector.log'],
                'thresholds': {
                    'cpu_percent': 50,
                    'memory_mb': 1024,
                    'restart_count': 3
                }
            },
            'logging': {
                'log_dir': '/var/log/system_monitor',
                'log_file': 'monitor.log',
                'json_log_file': 'monitor.json',
                'max_file_size': '10MB',
                'backup_count': 5,
                'log_level': 'INFO'
            },
            'alerts': {
                'enabled': True,
                'methods': ['log', 'syslog'],
                'suppression': {
                    'duplicate_interval': 300,
                    'max_alerts_per_hour': 20
                }
            },
            'retention': {
                'log_days': 30,
                'metrics_days': 7,
                'cleanup_interval': 86400
            }
        }
        logging.warning("使用默认配置")
    
    def get(self, key_path: str, default: Any = None) -> Any:
        """
        获取配置值
        
        Args:
            key_path: 配置键路径，使用点号分隔，如 'monitoring.system_check_interval'
            default: 默认值
            
        Returns:
            配置值
        """
        keys = key_path.split('.')
        value = self.config
        
        try:
            for key in keys:
                value = value[key]
            return value
        except (KeyError, TypeError):
            return default
    
    def set(self, key_path: str, value: Any) -> None:
        """
        设置配置值
        
        Args:
            key_path: 配置键路径
            value: 配置值
        """
        keys = key_path.split('.')
        config = self.config
        
        for key in keys[:-1]:
            if key not in config:
                config[key] = {}
            config = config[key]
        
        config[keys[-1]] = value
    
    def save_config(self) -> None:
        """保存配置到文件"""
        try:
            os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
            
            with open(self.config_path, 'w', encoding='utf-8') as file:
                yaml.dump(self.config, file, default_flow_style=False, 
                         allow_unicode=True, indent=2)
            
            logging.info(f"配置文件保存成功: {self.config_path}")
            
        except Exception as e:
            logging.error(f"配置文件保存失败: {e}")
    
    def reload_config(self) -> None:
        """重新加载配置文件"""
        self.load_config()
        logging.info("配置文件已重新加载")
    
    def validate_config(self) -> bool:
        """
        验证配置文件的有效性
        
        Returns:
            配置是否有效
        """
        required_sections = ['monitoring', 'thresholds', 'inno_smart_endo', 'logging', 'alerts']
        
        for section in required_sections:
            if section not in self.config:
                logging.error(f"配置文件缺少必需的节: {section}")
                return False
        
        # 验证数值范围
        cpu_warning = self.get('thresholds.cpu.warning', 0)
        cpu_critical = self.get('thresholds.cpu.critical', 0)
        
        if cpu_warning >= cpu_critical:
            logging.error("CPU警告阈值必须小于严重阈值")
            return False
        
        return True


# 全局配置管理器实例
config_manager = ConfigManager()
