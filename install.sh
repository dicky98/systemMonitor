#!/bin/bash
# 系统监控程序安装脚本

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 配置变量
INSTALL_DIR="/opt/system-monitor"
SERVICE_NAME="system-monitor"
LOG_DIR="/var/log/system_monitor"
CONFIG_DIR="/etc/system-monitor"

# 打印带颜色的消息
print_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 检查是否以root权限运行
check_root() {
    if [[ $EUID -ne 0 ]]; then
        print_error "此脚本需要root权限运行"
        echo "请使用: sudo $0"
        exit 1
    fi
}

# 检查系统要求
check_requirements() {
    print_info "检查系统要求..."
    
    # 检查操作系统
    if [[ ! -f /etc/os-release ]]; then
        print_error "无法确定操作系统版本"
        exit 1
    fi
    
    source /etc/os-release
    if [[ "$ID" != "ubuntu" ]]; then
        print_warning "此脚本专为Ubuntu设计，在其他系统上可能需要调整"
    fi
    
    # 检查Python版本
    if ! command -v python3 &> /dev/null; then
        print_error "Python 3 未安装"
        exit 1
    fi
    
    python_version=$(python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
    if [[ $(echo "$python_version < 3.6" | bc -l) -eq 1 ]]; then
        print_error "需要Python 3.6或更高版本，当前版本: $python_version"
        exit 1
    fi
    
    print_success "系统要求检查通过"
}

# 安装系统依赖
install_system_dependencies() {
    print_info "安装系统依赖..."
    
    apt-get update
    apt-get install -y \
        python3-pip \
        python3-venv \
        systemd \
        bc \
        curl \
        wget
    
    print_success "系统依赖安装完成"
}

# 创建目录结构
create_directories() {
    print_info "创建目录结构..."
    
    # 创建安装目录
    mkdir -p "$INSTALL_DIR"
    mkdir -p "$LOG_DIR"
    mkdir -p "$CONFIG_DIR"
    
    # 设置权限
    chmod 755 "$INSTALL_DIR"
    chmod 755 "$LOG_DIR"
    chmod 755 "$CONFIG_DIR"
    
    print_success "目录结构创建完成"
}

# 复制文件
copy_files() {
    print_info "复制程序文件..."
    
    # 复制源代码
    cp -r src/ "$INSTALL_DIR/"
    cp -r config/ "$INSTALL_DIR/"
    cp requirements.txt "$INSTALL_DIR/"
    
    # 复制配置文件到系统配置目录
    cp config/monitor_config.yaml "$CONFIG_DIR/"
    
    # 设置权限
    chmod -R 644 "$INSTALL_DIR/src/"
    chmod +x "$INSTALL_DIR/src/main_monitor.py"
    chmod 644 "$CONFIG_DIR/monitor_config.yaml"
    
    print_success "程序文件复制完成"
}

# 安装Python依赖
install_python_dependencies() {
    print_info "安装Python依赖..."
    
    cd "$INSTALL_DIR"
    
    # 创建虚拟环境
    python3 -m venv venv
    source venv/bin/activate
    
    # 升级pip
    pip install --upgrade pip
    
    # 安装依赖
    pip install -r requirements.txt
    
    print_success "Python依赖安装完成"
}

# 安装systemd服务
install_systemd_service() {
    print_info "安装systemd服务..."
    
    # 修改服务文件中的路径
    sed "s|/opt/system-monitor|$INSTALL_DIR|g" systemd/system-monitor.service > /etc/systemd/system/$SERVICE_NAME.service
    
    # 重新加载systemd
    systemctl daemon-reload
    
    # 启用服务
    systemctl enable $SERVICE_NAME
    
    print_success "systemd服务安装完成"
}

# 配置日志轮转
setup_log_rotation() {
    print_info "配置日志轮转..."
    
    cat > /etc/logrotate.d/system-monitor << EOF
$LOG_DIR/*.log {
    daily
    missingok
    rotate 30
    compress
    delaycompress
    notifempty
    create 644 root root
    postrotate
        systemctl reload $SERVICE_NAME || true
    endscript
}

$LOG_DIR/*.json {
    daily
    missingok
    rotate 7
    compress
    delaycompress
    notifempty
    create 644 root root
}
EOF
    
    print_success "日志轮转配置完成"
}

# 创建启动脚本
create_startup_script() {
    print_info "创建启动脚本..."
    
    cat > "$INSTALL_DIR/start_monitor.sh" << EOF
#!/bin/bash
# 系统监控程序启动脚本

cd "$INSTALL_DIR"
source venv/bin/activate
export PYTHONPATH="$INSTALL_DIR"
python3 src/main_monitor.py
EOF
    
    chmod +x "$INSTALL_DIR/start_monitor.sh"
    
    print_success "启动脚本创建完成"
}

# 验证安装
verify_installation() {
    print_info "验证安装..."
    
    # 检查文件是否存在
    if [[ ! -f "$INSTALL_DIR/src/main_monitor.py" ]]; then
        print_error "主程序文件不存在"
        return 1
    fi
    
    if [[ ! -f "/etc/systemd/system/$SERVICE_NAME.service" ]]; then
        print_error "systemd服务文件不存在"
        return 1
    fi
    
    # 检查Python依赖
    cd "$INSTALL_DIR"
    source venv/bin/activate
    if ! python3 -c "import psutil, yaml, requests, schedule, colorlog" 2>/dev/null; then
        print_error "Python依赖检查失败"
        return 1
    fi
    
    print_success "安装验证通过"
}

# 显示安装后信息
show_post_install_info() {
    print_success "系统监控程序安装完成！"
    echo
    echo "安装信息:"
    echo "  安装目录: $INSTALL_DIR"
    echo "  配置文件: $CONFIG_DIR/monitor_config.yaml"
    echo "  日志目录: $LOG_DIR"
    echo "  服务名称: $SERVICE_NAME"
    echo
    echo "常用命令:"
    echo "  启动服务: sudo systemctl start $SERVICE_NAME"
    echo "  停止服务: sudo systemctl stop $SERVICE_NAME"
    echo "  查看状态: sudo systemctl status $SERVICE_NAME"
    echo "  查看日志: sudo journalctl -u $SERVICE_NAME -f"
    echo "  编辑配置: sudo nano $CONFIG_DIR/monitor_config.yaml"
    echo
    echo "配置说明:"
    echo "  1. 编辑 $CONFIG_DIR/monitor_config.yaml 调整监控参数"
    echo "  2. 确保 inno_detector 服务正在运行"
    echo "  3. 根据需要配置邮件或Webhook告警"
    echo
    print_warning "请在启动服务前检查并调整配置文件！"
}

# 主安装流程
main() {
    echo "========================================"
    echo "    系统监控程序安装脚本"
    echo "========================================"
    echo
    
    check_root
    check_requirements
    install_system_dependencies
    create_directories
    copy_files
    install_python_dependencies
    install_systemd_service
    setup_log_rotation
    create_startup_script
    verify_installation
    show_post_install_info
    
    echo
    print_success "安装完成！"
}

# 运行主函数
main "$@"
