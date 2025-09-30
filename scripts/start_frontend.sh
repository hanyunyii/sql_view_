#!/bin/bash

# SQL View 前端启动脚本

# 获取脚本所在目录的父目录（项目根目录）
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

echo "项目根目录: $PROJECT_ROOT"
cd "$PROJECT_ROOT/frontend" || exit 1

# 检查 node_modules
if [ ! -d "node_modules" ]; then
    echo "错误: node_modules 不存在，请先运行 npm install"
    exit 1
fi

# 启动前端服务
echo "启动 Next.js 前端服务..."
npm run dev