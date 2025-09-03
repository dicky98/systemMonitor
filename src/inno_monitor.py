#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
InnoSmartEndo专项监控模块
监控inno_detector服务状态、进程信息、资源使用情况和日志
"""

import os
import re
import time
import psutil
import subprocess
import logging
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

from .config_manager import config_manager


@dataclass
class InnoServiceMetrics:
    """InnoSmartEndo服务指标数据类"""
    timestamp: datetime
    service_status: str
    service_active: bool
    service_enabled: bool
    process_pid: Optional[int]
    process_status: Optional[str]
    cpu_percent: float
    memory_mb: float
    memory_percent: float
    restart_count: int
    uptime_seconds: float
    log_errors: List[Dict[str, Any]]


class InnoSmartEndoMonitor:
    """InnoSmartEndo应用监控器"""
    
    def __init__(self):
        """初始化InnoSmartEndo监控器"""
        self.logger = logging.getLogger(__name__)
        self.service_name = config_manager.get('inno_smart_endo.service_name', 'inno_detector')
        self.process_name = config_manager.get('inno_smart_endo.process_name', 'inno_detector')
        self.log_paths = config_manager.get('inno_smart_endo.log_paths', [])
        
        # 重启计数器（时间窗口内的重启次数）
        self.restart_history = []
        self.last_service_status = None
        self.last_check_time = None
        
        # 日志文件监控状态
        self.log_file_positions = {}
        
    def get_service_status(self) -> Dict[str, Any]:
        """
        获取systemd服务状态
        
        Returns:
            服务状态字典
        """
        try:
            # 使用systemctl获取服务状态
            result = subprocess.run(
                ['systemctl', 'status', self.service_name],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            # 解析服务状态
            status_info = {
                'service_name': self.service_name,
                'active': False,
                'enabled': False,
                'status': 'unknown',
                'main_pid': None,
                'uptime_seconds': 0,
                'restart_count': 0
            }
            
            if result.returncode == 0:
                output = result.stdout
                
                # 解析Active状态
                if 'Active: active (running)' in output:
                    status_info['active'] = True
                    status_info['status'] = 'running'
                elif 'Active: inactive' in output:
                    status_info['status'] = 'inactive'
                elif 'Active: failed' in output:
                    status_info['status'] = 'failed'
                
                # 解析Main PID
                pid_match = re.search(r'Main PID: (\d+)', output)
                if pid_match:
                    status_info['main_pid'] = int(pid_match.group(1))
                
                # 解析运行时间
                uptime_match = re.search(r'Active: active \(running\) since (.+?);', output)
                if uptime_match:
                    try:
                        # 这里简化处理，实际可能需要更复杂的时间解析
                        status_info['uptime_seconds'] = self._parse_uptime_from_systemctl(output)
                    except Exception as e:
                        self.logger.warning(f"解析服务运行时间失败: {e}")
            
            # 检查服务是否启用
            enabled_result = subprocess.run(
                ['systemctl', 'is-enabled', self.service_name],
                capture_output=True,
                text=True,
                timeout=5
            )
            
            if enabled_result.returncode == 0 and 'enabled' in enabled_result.stdout:
                status_info['enabled'] = True
            
            # 更新重启计数
            self._update_restart_count(status_info)
            
            return status_info
            
        except subprocess.TimeoutExpired:
            self.logger.error(f"获取服务状态超时: {self.service_name}")
            return {'error': 'timeout'}
        except Exception as e:
            self.logger.error(f"获取服务状态失败: {e}")
            return {'error': str(e)}
    
    def _parse_uptime_from_systemctl(self, output: str) -> float:
        """
        从systemctl输出解析运行时间
        
        Args:
            output: systemctl status输出
            
        Returns:
            运行时间（秒）
        """
        # 简化实现，实际可能需要更复杂的解析
        uptime_patterns = [
            r'(\d+)h (\d+)min (\d+)s ago',
            r'(\d+)min (\d+)s ago',
            r'(\d+)s ago'
        ]
        
        for pattern in uptime_patterns:
            match = re.search(pattern, output)
            if match:
                groups = match.groups()
                if len(groups) == 3:  # hours, minutes, seconds
                    return int(groups[0]) * 3600 + int(groups[1]) * 60 + int(groups[2])
                elif len(groups) == 2:  # minutes, seconds
                    return int(groups[0]) * 60 + int(groups[1])
                elif len(groups) == 1:  # seconds
                    return int(groups[0])
        
        return 0
    
    def _update_restart_count(self, status_info: Dict[str, Any]) -> None:
        """
        更新重启计数
        
        Args:
            status_info: 服务状态信息
        """
        current_time = datetime.now()
        
        # 检测服务重启（从非运行状态变为运行状态）
        if (self.last_service_status is not None and 
            not self.last_service_status.get('active', False) and 
            status_info.get('active', False)):
            
            self.restart_history.append(current_time)
            self.logger.info(f"检测到服务重启: {self.service_name}")
        
        # 清理1小时前的重启记录
        one_hour_ago = current_time - timedelta(hours=1)
        self.restart_history = [t for t in self.restart_history if t > one_hour_ago]
        
        status_info['restart_count'] = len(self.restart_history)
        self.last_service_status = status_info.copy()
        self.last_check_time = current_time
    
    def get_process_metrics(self) -> Dict[str, Any]:
        """
        获取进程资源使用指标
        
        Returns:
            进程指标字典
        """
        try:
            process_metrics = {
                'process_name': self.process_name,
                'found': False,
                'pid': None,
                'status': None,
                'cpu_percent': 0,
                'memory_mb': 0,
                'memory_percent': 0,
                'threads': 0,
                'open_files': 0,
                'connections': 0
            }
            
            # 查找进程
            for proc in psutil.process_iter(['pid', 'name', 'status']):
                try:
                    if proc.info['name'] == self.process_name:
                        process_metrics['found'] = True
                        process_metrics['pid'] = proc.info['pid']
                        process_metrics['status'] = proc.info['status']
                        
                        # 获取详细进程信息
                        process = psutil.Process(proc.info['pid'])
                        
                        # CPU使用率
                        process_metrics['cpu_percent'] = process.cpu_percent()
                        
                        # 内存使用
                        memory_info = process.memory_info()
                        process_metrics['memory_mb'] = memory_info.rss / (1024 * 1024)
                        process_metrics['memory_percent'] = process.memory_percent()
                        
                        # 线程数
                        process_metrics['threads'] = process.num_threads()
                        
                        # 打开的文件数
                        try:
                            process_metrics['open_files'] = len(process.open_files())
                        except (psutil.AccessDenied, psutil.NoSuchProcess):
                            pass
                        
                        # 网络连接数
                        try:
                            process_metrics['connections'] = len(process.connections())
                        except (psutil.AccessDenied, psutil.NoSuchProcess):
                            pass
                        
                        break
                        
                except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                    continue
            
            return process_metrics
            
        except Exception as e:
            self.logger.error(f"获取进程指标失败: {e}")
            return {'error': str(e)}
    
    def check_log_errors(self) -> List[Dict[str, Any]]:
        """
        检查应用日志中的错误
        
        Returns:
            错误日志列表
        """
        errors = []
        
        for log_path in self.log_paths:
            try:
                if not os.path.exists(log_path):
                    continue
                
                # 获取文件当前位置
                current_position = self.log_file_positions.get(log_path, 0)
                
                with open(log_path, 'r', encoding='utf-8', errors='ignore') as f:
                    # 移动到上次读取的位置
                    f.seek(current_position)
                    
                    # 读取新内容
                    new_content = f.read()
                    
                    # 更新位置
                    self.log_file_positions[log_path] = f.tell()
                
                # 分析新内容中的错误
                if new_content:
                    log_errors = self._parse_log_errors(new_content, log_path)
                    errors.extend(log_errors)
                
            except Exception as e:
                self.logger.warning(f"读取日志文件失败 {log_path}: {e}")
        
        return errors
    
    def _parse_log_errors(self, content: str, log_path: str) -> List[Dict[str, Any]]:
        """
        解析日志内容中的错误
        
        Args:
            content: 日志内容
            log_path: 日志文件路径
            
        Returns:
            错误信息列表
        """
        errors = []
        
        # 定义错误模式
        error_patterns = [
            (r'ERROR.*', 'error'),
            (r'FATAL.*', 'critical'),
            (r'CRITICAL.*', 'critical'),
            (r'Exception.*', 'error'),
            (r'Traceback.*', 'error'),
            (r'Segmentation fault.*', 'critical'),
            (r'core dumped.*', 'critical'),
            (r'failed.*', 'warning'),
            (r'timeout.*', 'warning')
        ]
        
        lines = content.split('\n')
        
        for line_num, line in enumerate(lines, 1):
            line = line.strip()
            if not line:
                continue
            
            for pattern, severity in error_patterns:
                if re.search(pattern, line, re.IGNORECASE):
                    errors.append({
                        'timestamp': datetime.now().isoformat(),
                        'log_file': log_path,
                        'line_number': line_num,
                        'severity': severity,
                        'message': line,
                        'pattern_matched': pattern
                    })
                    break
        
        return errors
    
    def get_all_metrics(self) -> InnoServiceMetrics:
        """
        获取所有InnoSmartEndo指标
        
        Returns:
            服务指标对象
        """
        try:
            service_status = self.get_service_status()
            process_metrics = self.get_process_metrics()
            log_errors = self.check_log_errors()
            
            return InnoServiceMetrics(
                timestamp=datetime.now(),
                service_status=service_status.get('status', 'unknown'),
                service_active=service_status.get('active', False),
                service_enabled=service_status.get('enabled', False),
                process_pid=process_metrics.get('pid'),
                process_status=process_metrics.get('status'),
                cpu_percent=process_metrics.get('cpu_percent', 0),
                memory_mb=process_metrics.get('memory_mb', 0),
                memory_percent=process_metrics.get('memory_percent', 0),
                restart_count=service_status.get('restart_count', 0),
                uptime_seconds=service_status.get('uptime_seconds', 0),
                log_errors=log_errors
            )
            
        except Exception as e:
            self.logger.error(f"获取InnoSmartEndo指标失败: {e}")
            return InnoServiceMetrics(
                timestamp=datetime.now(),
                service_status='error',
                service_active=False,
                service_enabled=False,
                process_pid=None,
                process_status=None,
                cpu_percent=0,
                memory_mb=0,
                memory_percent=0,
                restart_count=0,
                uptime_seconds=0,
                log_errors=[]
            )
    
    def check_service_anomalies(self, metrics: InnoServiceMetrics) -> List[Dict[str, Any]]:
        """
        检查服务异常情况
        
        Args:
            metrics: 服务指标
            
        Returns:
            异常情况列表
        """
        anomalies = []
        
        # 检查服务状态
        if not metrics.service_active:
            anomalies.append({
                'type': 'service_inactive',
                'severity': 'critical',
                'message': f'服务 {self.service_name} 未运行',
                'service_status': metrics.service_status
            })
        
        # 检查进程状态
        if metrics.service_active and metrics.process_pid is None:
            anomalies.append({
                'type': 'process_not_found',
                'severity': 'critical',
                'message': f'服务运行但找不到进程 {self.process_name}',
                'service_status': metrics.service_status
            })
        
        # 检查CPU使用率
        cpu_threshold = config_manager.get('inno_smart_endo.thresholds.cpu_percent', 50)
        if metrics.cpu_percent > cpu_threshold:
            anomalies.append({
                'type': 'high_cpu_usage',
                'severity': 'warning',
                'message': f'应用CPU使用率过高: {metrics.cpu_percent:.1f}%',
                'cpu_percent': metrics.cpu_percent,
                'threshold': cpu_threshold
            })
        
        # 检查内存使用
        memory_threshold = config_manager.get('inno_smart_endo.thresholds.memory_mb', 1024)
        if metrics.memory_mb > memory_threshold:
            anomalies.append({
                'type': 'high_memory_usage',
                'severity': 'warning',
                'message': f'应用内存使用过高: {metrics.memory_mb:.1f}MB',
                'memory_mb': metrics.memory_mb,
                'threshold': memory_threshold
            })
        
        # 检查重启次数
        restart_threshold = config_manager.get('inno_smart_endo.thresholds.restart_count', 3)
        if metrics.restart_count >= restart_threshold:
            anomalies.append({
                'type': 'frequent_restarts',
                'severity': 'warning',
                'message': f'服务频繁重启: {metrics.restart_count}次/小时',
                'restart_count': metrics.restart_count,
                'threshold': restart_threshold
            })
        
        # 检查日志错误
        if metrics.log_errors:
            critical_errors = [e for e in metrics.log_errors if e['severity'] == 'critical']
            if critical_errors:
                anomalies.append({
                    'type': 'critical_log_errors',
                    'severity': 'critical',
                    'message': f'检测到{len(critical_errors)}个严重日志错误',
                    'error_count': len(critical_errors),
                    'errors': critical_errors[:5]  # 只包含前5个错误
                })
            
            error_count = len([e for e in metrics.log_errors if e['severity'] == 'error'])
            if error_count > 0:
                anomalies.append({
                    'type': 'log_errors',
                    'severity': 'warning',
                    'message': f'检测到{error_count}个日志错误',
                    'error_count': error_count
                })
        
        return anomalies
