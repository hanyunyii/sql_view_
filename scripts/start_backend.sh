#!/bin/bash

# SQL View 后端启动脚本

# 获取脚本所在目录的父目录（项目根目录）
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

echo "项目根目录: $PROJECT_ROOT"
cd "$PROJECT_ROOT" || exit 1

# 检查虚拟环境
if [ ! -d ".venv" ]; then
    echo "错误: 虚拟环境不存在，请先运行 python3 -m venv .venv"
    exit 1
fi

# 激活虚拟环境
source .venv/bin/activate

# 检查 .env 文件
if [ ! -f ".env" ]; then
    echo "警告: .env 文件不存在，将使用默认配置"
    echo "建议复制 .env.example 并修改配置"
fi

# 启动后端服务
echo "启动 FastAPI 后端服务..."
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload