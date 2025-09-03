#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
系统资源监控模块
监控CPU、内存、磁盘空间、网络连接等系统基础指标
"""

import psutil
import time
import socket
import subprocess
import logging
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime

from .config_manager import config_manager


@dataclass
class SystemMetrics:
    """系统指标数据类"""
    timestamp: datetime
    cpu_percent: float
    cpu_count: int
    memory_percent: float
    memory_used_gb: float
    memory_total_gb: float
    disk_usage: Dict[str, Dict[str, float]]
    network_status: Dict[str, bool]
    load_average: Tuple[float, float, float]
    uptime_seconds: float


class SystemMonitor:
    """系统资源监控器"""
    
    def __init__(self):
        """初始化系统监控器"""
        self.logger = logging.getLogger(__name__)
        self.cpu_history = []  # CPU使用率历史记录
        self.max_history_size = 100
        
    def get_cpu_metrics(self) -> Dict[str, Any]:
        """
        获取CPU指标
        
        Returns:
            CPU指标字典
        """
        try:
            # 获取CPU使用率（1秒采样）
            cpu_percent = psutil.cpu_percent(interval=1)
            cpu_count = psutil.cpu_count()
            cpu_count_logical = psutil.cpu_count(logical=True)
            
            # 获取每个CPU核心的使用率
            cpu_per_core = psutil.cpu_percent(interval=None, percpu=True)
            
            # 获取CPU频率
            cpu_freq = psutil.cpu_freq()
            
            # 记录CPU历史
            self.cpu_history.append({
                'timestamp': datetime.now(),
                'cpu_percent': cpu_percent
            })
            
            # 保持历史记录大小
            if len(self.cpu_history) > self.max_history_size:
                self.cpu_history.pop(0)
            
            return {
                'cpu_percent': cpu_percent,
                'cpu_count_physical': cpu_count,
                'cpu_count_logical': cpu_count_logical,
                'cpu_per_core': cpu_per_core,
                'cpu_freq_current': cpu_freq.current if cpu_freq else None,
                'cpu_freq_max': cpu_freq.max if cpu_freq else None,
                'cpu_freq_min': cpu_freq.min if cpu_freq else None
            }
            
        except Exception as e:
            self.logger.error(f"获取CPU指标失败: {e}")
            return {}
    
    def get_memory_metrics(self) -> Dict[str, Any]:
        """
        获取内存指标
        
        Returns:
            内存指标字典
        """
        try:
            # 虚拟内存
            virtual_memory = psutil.virtual_memory()
            
            # 交换内存
            swap_memory = psutil.swap_memory()
            
            return {
                'memory_total_gb': virtual_memory.total / (1024**3),
                'memory_used_gb': virtual_memory.used / (1024**3),
                'memory_available_gb': virtual_memory.available / (1024**3),
                'memory_percent': virtual_memory.percent,
                'memory_free_gb': virtual_memory.free / (1024**3),
                'memory_cached_gb': getattr(virtual_memory, 'cached', 0) / (1024**3),
                'memory_buffers_gb': getattr(virtual_memory, 'buffers', 0) / (1024**3),
                'swap_total_gb': swap_memory.total / (1024**3),
                'swap_used_gb': swap_memory.used / (1024**3),
                'swap_percent': swap_memory.percent
            }
            
        except Exception as e:
            self.logger.error(f"获取内存指标失败: {e}")
            return {}
    
    def get_disk_metrics(self) -> Dict[str, Dict[str, Any]]:
        """
        获取磁盘指标
        
        Returns:
            磁盘指标字典
        """
        disk_metrics = {}
        
        try:
            # 获取配置的监控路径
            monitor_paths = config_manager.get('thresholds.disk.paths', ['/'])
            
            for path in monitor_paths:
                try:
                    disk_usage = psutil.disk_usage(path)
                    
                    disk_metrics[path] = {
                        'total_gb': disk_usage.total / (1024**3),
                        'used_gb': disk_usage.used / (1024**3),
                        'free_gb': disk_usage.free / (1024**3),
                        'percent': (disk_usage.used / disk_usage.total) * 100
                    }
                    
                except Exception as e:
                    self.logger.warning(f"获取磁盘指标失败 {path}: {e}")
                    disk_metrics[path] = {'error': str(e)}
            
            # 获取磁盘IO统计
            try:
                disk_io = psutil.disk_io_counters()
                if disk_io:
                    disk_metrics['io_stats'] = {
                        'read_count': disk_io.read_count,
                        'write_count': disk_io.write_count,
                        'read_bytes': disk_io.read_bytes,
                        'write_bytes': disk_io.write_bytes,
                        'read_time': disk_io.read_time,
                        'write_time': disk_io.write_time
                    }
            except Exception as e:
                self.logger.warning(f"获取磁盘IO统计失败: {e}")
            
        except Exception as e:
            self.logger.error(f"获取磁盘指标失败: {e}")
        
        return disk_metrics
    
    def get_network_metrics(self) -> Dict[str, Any]:
        """
        获取网络指标
        
        Returns:
            网络指标字典
        """
        network_metrics = {}
        
        try:
            # 网络IO统计
            net_io = psutil.net_io_counters()
            if net_io:
                network_metrics['io_stats'] = {
                    'bytes_sent': net_io.bytes_sent,
                    'bytes_recv': net_io.bytes_recv,
                    'packets_sent': net_io.packets_sent,
                    'packets_recv': net_io.packets_recv,
                    'errin': net_io.errin,
                    'errout': net_io.errout,
                    'dropin': net_io.dropin,
                    'dropout': net_io.dropout
                }
            
            # 网络连接测试
            test_hosts = config_manager.get('thresholds.network.test_hosts', ['8.8.8.8'])
            timeout = config_manager.get('thresholds.network.timeout', 5)
            
            connectivity_status = {}
            for host in test_hosts:
                connectivity_status[host] = self._test_network_connectivity(host, timeout)
            
            network_metrics['connectivity'] = connectivity_status
            
            # 网络接口信息
            network_interfaces = {}
            for interface, addrs in psutil.net_if_addrs().items():
                interface_info = []
                for addr in addrs:
                    interface_info.append({
                        'family': str(addr.family),
                        'address': addr.address,
                        'netmask': addr.netmask,
                        'broadcast': addr.broadcast
                    })
                network_interfaces[interface] = interface_info
            
            network_metrics['interfaces'] = network_interfaces
            
        except Exception as e:
            self.logger.error(f"获取网络指标失败: {e}")
        
        return network_metrics
    
    def _test_network_connectivity(self, host: str, timeout: int) -> bool:
        """
        测试网络连接性
        
        Args:
            host: 目标主机
            timeout: 超时时间
            
        Returns:
            连接是否成功
        """
        try:
            socket.setdefaulttimeout(timeout)
            socket.socket(socket.AF_INET, socket.SOCK_STREAM).connect((host, 53))
            return True
        except Exception:
            return False
    
    def get_system_load(self) -> Dict[str, Any]:
        """
        获取系统负载信息
        
        Returns:
            系统负载字典
        """
        try:
            # 系统负载平均值
            load_avg = psutil.getloadavg()
            
            # 系统启动时间
            boot_time = psutil.boot_time()
            uptime = time.time() - boot_time
            
            # 进程统计
            process_count = len(psutil.pids())
            
            return {
                'load_1min': load_avg[0],
                'load_5min': load_avg[1],
                'load_15min': load_avg[2],
                'uptime_seconds': uptime,
                'uptime_days': uptime / 86400,
                'process_count': process_count,
                'boot_time': datetime.fromtimestamp(boot_time).isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"获取系统负载失败: {e}")
            return {}
    
    def get_all_metrics(self) -> SystemMetrics:
        """
        获取所有系统指标
        
        Returns:
            系统指标对象
        """
        try:
            cpu_metrics = self.get_cpu_metrics()
            memory_metrics = self.get_memory_metrics()
            disk_metrics = self.get_disk_metrics()
            network_metrics = self.get_network_metrics()
            load_metrics = self.get_system_load()
            
            return SystemMetrics(
                timestamp=datetime.now(),
                cpu_percent=cpu_metrics.get('cpu_percent', 0),
                cpu_count=cpu_metrics.get('cpu_count_physical', 0),
                memory_percent=memory_metrics.get('memory_percent', 0),
                memory_used_gb=memory_metrics.get('memory_used_gb', 0),
                memory_total_gb=memory_metrics.get('memory_total_gb', 0),
                disk_usage=disk_metrics,
                network_status=network_metrics.get('connectivity', {}),
                load_average=(
                    load_metrics.get('load_1min', 0),
                    load_metrics.get('load_5min', 0),
                    load_metrics.get('load_15min', 0)
                ),
                uptime_seconds=load_metrics.get('uptime_seconds', 0)
            )
            
        except Exception as e:
            self.logger.error(f"获取系统指标失败: {e}")
            return SystemMetrics(
                timestamp=datetime.now(),
                cpu_percent=0, cpu_count=0, memory_percent=0,
                memory_used_gb=0, memory_total_gb=0, disk_usage={},
                network_status={}, load_average=(0, 0, 0), uptime_seconds=0
            )
    
    def check_cpu_sustained_high_usage(self) -> Optional[Dict[str, Any]]:
        """
        检查CPU是否持续高使用率
        
        Returns:
            如果检测到持续高使用率，返回告警信息
        """
        if len(self.cpu_history) < 5:  # 需要足够的历史数据
            return None
        
        warning_threshold = config_manager.get('thresholds.cpu.warning', 70)
        critical_threshold = config_manager.get('thresholds.cpu.critical', 85)
        sustained_duration = config_manager.get('thresholds.cpu.sustained_duration', 300)
        
        now = datetime.now()
        recent_high_usage = []
        
        for record in self.cpu_history:
            if (now - record['timestamp']).total_seconds() <= sustained_duration:
                if record['cpu_percent'] >= warning_threshold:
                    recent_high_usage.append(record)
        
        if len(recent_high_usage) >= 5:  # 至少5个采样点
            avg_cpu = sum(r['cpu_percent'] for r in recent_high_usage) / len(recent_high_usage)
            
            severity = 'critical' if avg_cpu >= critical_threshold else 'warning'
            
            return {
                'type': 'cpu_sustained_high_usage',
                'severity': severity,
                'message': f'CPU持续高使用率: {avg_cpu:.1f}% (持续{len(recent_high_usage)}个采样点)',
                'avg_cpu_percent': avg_cpu,
                'duration_samples': len(recent_high_usage),
                'threshold': critical_threshold if severity == 'critical' else warning_threshold
            }
        
        return None
