#!/bin/bash
# 情感舆论分析系统 - 网页版启动脚本
# 一键启动后端服务和前端网页

set -e

# 颜色定义
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# 获取当前目录
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WEB_DIR="$PROJECT_DIR/web_frontend"

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}  情感舆论分析系统 - 网页版启动程序${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""

# 检查端口占用
echo -e "${YELLOW}[检查]${NC} 检查端口 8000 是否被占用..."
if lsof -i :8000 > /dev/null 2>&1; then
    echo -e "${YELLOW}[警告]${NC} 端口 8000 已被占用"
    echo "你可以选择："
    echo "  1. 停止占用端口的程序"
    echo "  2. 修改 main.py 中的端口号"
    echo ""
    read -p "是否继续启动？(y/n) " -n 1 -r
    echo ""
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
else
    echo -e "${GREEN}[通过]${NC} 端口 8000 可用"
fi
echo ""

# 启动后端服务
echo -e "${YELLOW}[启动]${NC} 启动后端API服务..."
echo -e "${CYAN}   服务将在后台运行${NC}"
echo -e "${CYAN}   API地址: http://localhost:8000${NC}"
echo -e "${CYAN}   文档地址: http://localhost:8000/docs${NC}"
echo ""

cd "$PROJECT_DIR/sentiment_analysis_backend"
python3 main.py > "$PROJECT_DIR/backend.log" 2>&1 &
BACKEND_PID=$!

# 保存PID到文件
echo $BACKEND_PID > "$PROJECT_DIR/backend.pid"

# 等待服务启动
echo -e "${YELLOW}[等待]${NC} 等待后端服务启动..."
attempts=0
max_attempts=15

while [ $attempts -lt $max_attempts ]; do
    if curl -s http://localhost:8000 > /dev/null 2>&1; then
        echo -e "${GREEN}[成功]${NC} 后端服务已启动"
        break
    fi
    sleep 1
    attempts=$((attempts + 1))
    echo -e "${CYAN}[信息]${NC} 等待服务响应... ($attempts/$max_attempts)"
done

if [ $attempts -eq $max_attempts ]; then
    echo -e "${YELLOW}[警告]${NC} 服务启动超时，请检查日志"
fi
echo ""

# 启动前端网页
echo -e "${GREEN}[完成]${NC} 系统启动完成！"
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}  系统运行中！${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""
echo -e "${CYAN}📊 网页访问地址:${NC}"
echo -e "   ${YELLOW}http://localhost:8000${NC}"
echo ""
echo -e "${CYAN}📱 使用说明:${NC}"
echo -e "   1. 打开浏览器访问 http://localhost:8000"
echo -e "   2. 输入关键词，点击\"开始情感分析\""
echo -e "   3. 查看分析结果和可视化图表"
echo -e "   4. 在历史记录中查看之前的分析"
echo ""
echo -e "${CYAN}📋 管理命令:${NC}"
echo -e "   - 查看日志: tail -f $PROJECT_DIR/backend.log"
echo -e "   - 停止服务: kill $BACKEND_PID"
echo -e "   - 重启服务: 重新运行本脚本"
echo ""
echo -e "${YELLOW}提示:${NC}"
echo -e "   按 Ctrl+C 不会停止服务"
echo -e "   服务将在后台继续运行"
echo ""
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}  祝你使用愉快！${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""

# 询问是否打开浏览器
read -p "是否现在打开浏览器访问系统？(y/n) " -n 1 -r
echo ""
if [[ $REPLY =~ ^[Yy]$ ]]; then
    if command -v open > /dev/null; then
        open "http://localhost:8000"
    elif command -v xdg-open > /dev/null; then
        xdg-open "http://localhost:8000"
    elif command -v start > /dev/null; then
        start "http://localhost:8000"
    else
        echo -e "${YELLOW}请手动打开浏览器访问: http://localhost:8000${NC}"
    fi
fi

echo ""
echo -e "${CYAN}服务正在后台运行，可以使用上面的管理命令进行控制。${NC}"
echo ""
