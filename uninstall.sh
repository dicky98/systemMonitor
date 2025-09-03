#!/bin/bash
# 系统监控程序卸载脚本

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

# 确认卸载
confirm_uninstall() {
    echo "========================================"
    echo "    系统监控程序卸载脚本"
    echo "========================================"
    echo
    print_warning "此操作将完全删除系统监控程序及其所有数据！"
    echo
    echo "将要删除的内容："
    echo "  - 程序文件: $INSTALL_DIR"
    echo "  - 配置文件: $CONFIG_DIR"
    echo "  - 日志文件: $LOG_DIR"
    echo "  - systemd服务: $SERVICE_NAME"
    echo "  - 日志轮转配置"
    echo
    
    read -p "确定要继续卸载吗？(输入 'yes' 确认): " confirm
    
    if [[ "$confirm" != "yes" ]]; then
        print_info "卸载已取消"
        exit 0
    fi
}

# 停止和禁用服务
stop_service() {
    print_info "停止和禁用服务..."
    
    # 检查服务是否存在
    if systemctl list-unit-files | grep -q "$SERVICE_NAME.service"; then
        # 停止服务
        if systemctl is-active --quiet $SERVICE_NAME; then
            systemctl stop $SERVICE_NAME
            print_success "服务已停止"
        fi
        
        # 禁用服务
        if systemctl is-enabled --quiet $SERVICE_NAME; then
            systemctl disable $SERVICE_NAME
            print_success "服务已禁用"
        fi
    else
        print_warning "服务不存在，跳过"
    fi
}

# 删除systemd服务文件
remove_systemd_service() {
    print_info "删除systemd服务文件..."
    
    if [[ -f "/etc/systemd/system/$SERVICE_NAME.service" ]]; then
        rm -f "/etc/systemd/system/$SERVICE_NAME.service"
        systemctl daemon-reload
        print_success "systemd服务文件已删除"
    else
        print_warning "systemd服务文件不存在"
    fi
}

# 删除程序文件
remove_program_files() {
    print_info "删除程序文件..."
    
    if [[ -d "$INSTALL_DIR" ]]; then
        rm -rf "$INSTALL_DIR"
        print_success "程序文件已删除: $INSTALL_DIR"
    else
        print_warning "程序目录不存在: $INSTALL_DIR"
    fi
}

# 删除配置文件
remove_config_files() {
    print_info "删除配置文件..."
    
    if [[ -d "$CONFIG_DIR" ]]; then
        rm -rf "$CONFIG_DIR"
        print_success "配置文件已删除: $CONFIG_DIR"
    else
        print_warning "配置目录不存在: $CONFIG_DIR"
    fi
}

# 删除日志文件
remove_log_files() {
    print_info "删除日志文件..."
    
    read -p "是否删除所有日志文件？(y/N): " delete_logs
    
    if [[ "$delete_logs" =~ ^[Yy]$ ]]; then
        if [[ -d "$LOG_DIR" ]]; then
            rm -rf "$LOG_DIR"
            print_success "日志文件已删除: $LOG_DIR"
        else
            print_warning "日志目录不存在: $LOG_DIR"
        fi
    else
        print_info "保留日志文件: $LOG_DIR"
    fi
}

# 删除日志轮转配置
remove_logrotate_config() {
    print_info "删除日志轮转配置..."
    
    if [[ -f "/etc/logrotate.d/system-monitor" ]]; then
        rm -f "/etc/logrotate.d/system-monitor"
        print_success "日志轮转配置已删除"
    else
        print_warning "日志轮转配置不存在"
    fi
}

# 清理Python包（可选）
cleanup_python_packages() {
    print_info "清理Python包..."
    
    read -p "是否卸载Python依赖包？(这可能影响其他程序) (y/N): " cleanup_packages
    
    if [[ "$cleanup_packages" =~ ^[Yy]$ ]]; then
        print_warning "卸载Python包..."
        
        # 这里只是示例，实际可能需要更谨慎的处理
        packages_to_remove=(
            "psutil"
            "pyyaml"
            "requests"
            "schedule"
            "colorlog"
            "python-systemd"
            "watchdog"
        )
        
        for package in "${packages_to_remove[@]}"; do
            if pip3 show "$package" >/dev/null 2>&1; then
                print_warning "发现包 $package，建议手动检查是否可以安全卸载"
            fi
        done
        
        print_info "请手动检查和卸载不需要的Python包"
    else
        print_info "保留Python依赖包"
    fi
}

# 验证卸载
verify_uninstall() {
    print_info "验证卸载..."
    
    issues_found=false
    
    # 检查服务是否还存在
    if systemctl list-unit-files | grep -q "$SERVICE_NAME.service"; then
        print_error "systemd服务仍然存在"
        issues_found=true
    fi
    
    # 检查程序目录是否还存在
    if [[ -d "$INSTALL_DIR" ]]; then
        print_error "程序目录仍然存在: $INSTALL_DIR"
        issues_found=true
    fi
    
    # 检查配置目录是否还存在
    if [[ -d "$CONFIG_DIR" ]]; then
        print_error "配置目录仍然存在: $CONFIG_DIR"
        issues_found=true
    fi
    
    # 检查systemd服务文件是否还存在
    if [[ -f "/etc/systemd/system/$SERVICE_NAME.service" ]]; then
        print_error "systemd服务文件仍然存在"
        issues_found=true
    fi
    
    # 检查日志轮转配置是否还存在
    if [[ -f "/etc/logrotate.d/system-monitor" ]]; then
        print_error "日志轮转配置仍然存在"
        issues_found=true
    fi
    
    if [[ "$issues_found" == "false" ]]; then
        print_success "卸载验证通过"
    else
        print_warning "发现一些残留文件，可能需要手动清理"
    fi
}

# 显示卸载后信息
show_post_uninstall_info() {
    print_success "系统监控程序卸载完成！"
    echo
    echo "已删除的内容："
    echo "  ✓ 程序文件"
    echo "  ✓ 配置文件"
    echo "  ✓ systemd服务"
    echo "  ✓ 日志轮转配置"
    
    if [[ -d "$LOG_DIR" ]]; then
        echo "  - 日志文件 (保留)"
    else
        echo "  ✓ 日志文件"
    fi
    
    echo
    print_info "如果将来需要重新安装，请运行 install.sh 脚本"
    
    if [[ -d "$LOG_DIR" ]]; then
        echo
        print_warning "日志文件保留在: $LOG_DIR"
        print_info "如需删除，请手动执行: sudo rm -rf $LOG_DIR"
    fi
}

# 主卸载流程
main() {
    check_root
    confirm_uninstall
    
    echo
    print_info "开始卸载系统监控程序..."
    
    stop_service
    remove_systemd_service
    remove_program_files
    remove_config_files
    remove_log_files
    remove_logrotate_config
    cleanup_python_packages
    verify_uninstall
    show_post_uninstall_info
    
    echo
    print_success "卸载完成！"
}

# 运行主函数
main "$@"
