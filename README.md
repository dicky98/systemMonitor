# 系统监控程序

专为Ubuntu系统和InnoSmartEndo应用（inno_detector服务）设计的综合监控解决方案。

## 功能特性

### 🖥️ 系统资源监控
- **CPU使用率监控**: 实时监控CPU使用率，支持持续高使用率检测
- **内存使用监控**: 监控物理内存和交换内存使用情况
- **磁盘空间监控**: 监控多个磁盘分区的使用率
- **网络连接监控**: 测试网络连通性和监控网络IO统计
- **系统负载监控**: 监控系统负载平均值和进程数量

### 🔧 InnoSmartEndo专项监控
- **服务状态监控**: 监控inno_detector systemd服务状态
- **进程资源监控**: 监控应用进程的CPU和内存使用
- **服务重启检测**: 自动检测和统计服务重启次数
- **日志错误分析**: 实时分析应用日志中的错误和异常
- **服务可用性监控**: 监控服务运行时间和可用性

### 📊 日志记录系统
- **结构化日志**: 支持JSON格式的结构化日志记录
- **日志轮转**: 自动日志轮转，防止磁盘空间耗尽
- **多级别日志**: 支持DEBUG、INFO、WARNING、ERROR、CRITICAL级别
- **彩色控制台输出**: 控制台日志支持彩色输出，便于查看
- **日志清理**: 自动清理过期日志文件

### 🚨 智能告警系统
- **多种告警方式**: 支持日志、系统日志、邮件、Webhook告警
- **告警抑制**: 防止重复告警和告警风暴
- **分级告警**: 支持INFO、WARNING、CRITICAL三个级别
- **定期摘要**: 自动生成和发送定期监控摘要报告
- **告警统计**: 提供告警频率和类型统计

## 系统要求

- **操作系统**: Ubuntu 18.04+ (其他Linux发行版可能需要调整)
- **Python版本**: Python 3.6+
- **权限要求**: 建议以root权限运行以获得完整监控功能
- **依赖服务**: systemd (用于服务管理)

## 快速安装

### 1. 下载源码
```bash
git clone <repository-url>
cd systemMonitor
```

### 2. 运行安装脚本
```bash
sudo chmod +x install.sh
sudo ./install.sh
```

### 3. 配置监控参数
```bash
sudo nano /etc/system-monitor/monitor_config.yaml
```

### 4. 启动服务
```bash
sudo systemctl start system-monitor
sudo systemctl enable system-monitor
```

## 配置说明

### 主配置文件: `/etc/system-monitor/monitor_config.yaml`

#### 监控间隔设置
```yaml
monitoring:
  system_check_interval: 30      # 系统资源检查间隔（秒）
  service_check_interval: 10     # 服务状态检查间隔（秒）
  log_check_interval: 60         # 日志文件检查间隔（秒）
```

#### 系统资源阈值
```yaml
thresholds:
  cpu:
    warning: 70                  # CPU使用率警告阈值（%）
    critical: 85                 # CPU使用率严重阈值（%）
    sustained_duration: 300      # 持续时间阈值（秒）
  
  memory:
    warning: 75                  # 内存使用率警告阈值（%）
    critical: 90                 # 内存使用率严重阈值（%）
  
  disk:
    warning: 80                  # 磁盘使用率警告阈值（%）
    critical: 95                 # 磁盘使用率严重阈值（%）
    paths:                       # 监控的磁盘路径
      - "/"
      - "/var"
      - "/tmp"
```

#### InnoSmartEndo配置
```yaml
inno_smart_endo:
  service_name: "inno_detector"  # systemd服务名
  process_name: "inno_detector"  # 进程名
  log_paths:                     # 应用日志路径
    - "/var/log/inno_detector.log"
    - "/var/log/syslog"
  
  thresholds:
    cpu_percent: 50              # 应用CPU使用率阈值（%）
    memory_mb: 1024              # 应用内存使用阈值（MB）
    restart_count: 3             # 重启次数阈值（1小时内）
```

#### 告警配置
```yaml
alerts:
  enabled: true
  methods:
    - "log"                      # 记录到日志
    - "syslog"                   # 发送到系统日志
    - "email"                    # 邮件告警（需要配置SMTP）
    - "webhook"                  # Webhook告警
  
  # 邮件配置
  email:
    smtp_server: "smtp.gmail.com"
    smtp_port: 587
    username: "your-email@gmail.com"
    password: "your-app-password"
    from_addr: "monitor@yourdomain.com"
    to_addrs:
      - "admin@yourdomain.com"
```

## 使用指南

### 服务管理命令
```bash
# 启动服务
sudo systemctl start system-monitor

# 停止服务
sudo systemctl stop system-monitor

# 重启服务
sudo systemctl restart system-monitor

# 查看服务状态
sudo systemctl status system-monitor

# 启用开机自启
sudo systemctl enable system-monitor

# 禁用开机自启
sudo systemctl disable system-monitor
```

### 日志查看
```bash
# 查看实时日志
sudo journalctl -u system-monitor -f

# 查看最近的日志
sudo journalctl -u system-monitor -n 100

# 查看JSON格式日志
sudo tail -f /var/log/system_monitor/monitor.json

# 查看普通格式日志
sudo tail -f /var/log/system_monitor/monitor.log
```

### 配置重载
```bash
# 修改配置后重启服务
sudo systemctl restart system-monitor

# 或者发送HUP信号重载配置
sudo systemctl reload system-monitor
```

## 监控指标说明

### 系统指标
- **CPU使用率**: 整体CPU使用百分比
- **内存使用率**: 物理内存使用百分比
- **磁盘使用率**: 各分区磁盘使用百分比
- **网络连通性**: 到指定主机的网络连接状态
- **系统负载**: 1分钟、5分钟、15分钟负载平均值

### InnoSmartEndo指标
- **服务状态**: systemd服务运行状态
- **进程状态**: 应用进程运行状态和资源使用
- **重启次数**: 1小时内的服务重启次数
- **日志错误**: 应用日志中的错误和异常数量
- **运行时间**: 服务连续运行时间

## 故障排除

### 常见问题

#### 1. 服务启动失败
```bash
# 查看详细错误信息
sudo journalctl -u system-monitor -n 50

# 检查配置文件语法
python3 -c "import yaml; yaml.safe_load(open('/etc/system-monitor/monitor_config.yaml'))"

# 检查权限
sudo ls -la /opt/system-monitor/
sudo ls -la /var/log/system_monitor/
```

#### 2. 无法监控inno_detector服务
```bash
# 检查inno_detector服务状态
sudo systemctl status inno_detector

# 检查服务名配置是否正确
grep service_name /etc/system-monitor/monitor_config.yaml

# 检查进程是否存在
ps aux | grep inno_detector
```

#### 3. 告警不工作
```bash
# 测试告警配置
sudo python3 -c "
import sys
sys.path.append('/opt/system-monitor')
from src.alert_manager import alert_manager
print(alert_manager.test_alert_methods())
"

# 检查邮件配置
sudo python3 -c "
import smtplib
# 测试SMTP连接
"
```

#### 4. 日志文件过大
```bash
# 手动执行日志轮转
sudo logrotate -f /etc/logrotate.d/system-monitor

# 检查日志轮转配置
sudo cat /etc/logrotate.d/system-monitor

# 清理旧日志
sudo find /var/log/system_monitor/ -name "*.log.*" -mtime +30 -delete
```

### 性能优化

#### 调整监控间隔
如果系统资源有限，可以增加监控间隔：
```yaml
monitoring:
  system_check_interval: 60     # 从30秒增加到60秒
  service_check_interval: 30    # 从10秒增加到30秒
```

#### 减少监控项目
可以注释掉不需要的磁盘路径或网络测试主机：
```yaml
thresholds:
  disk:
    paths:
      - "/"
      # - "/var"    # 注释掉不需要的路径
      # - "/tmp"
  
  network:
    test_hosts:
      - "8.8.8.8"
      # - "114.114.114.114"  # 注释掉额外的测试主机
```

## 开发和扩展

### 项目结构
```
systemMonitor/
├── src/                    # 源代码目录
│   ├── __init__.py
│   ├── config_manager.py   # 配置管理
│   ├── system_monitor.py   # 系统监控
│   ├── inno_monitor.py     # InnoSmartEndo监控
│   ├── logger_manager.py   # 日志管理
│   ├── alert_manager.py    # 告警管理
│   └── main_monitor.py     # 主程序
├── config/                 # 配置文件
│   └── monitor_config.yaml
├── systemd/               # systemd服务文件
│   └── system-monitor.service
├── requirements.txt       # Python依赖
├── install.sh            # 安装脚本
└── README.md             # 说明文档
```

### 添加自定义监控
可以通过扩展现有模块来添加自定义监控功能。例如，在`system_monitor.py`中添加新的监控方法。

### 添加新的告警方式
可以在`alert_manager.py`中添加新的告警方法，如短信、钉钉、企业微信等。

## 许可证

本项目采用MIT许可证。详见LICENSE文件。

## 支持

如有问题或建议，请提交Issue或联系开发团队。
