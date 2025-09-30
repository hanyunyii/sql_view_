#!/bin/bash

# SQL View 后端停止脚本

echo "停止后端服务..."

# 查找并终止 uvicorn 进程
PID=$(ps aux | grep "uvicorn backend.main:app" | grep -v grep | awk '{print $2}')

if [ -z "$PID" ]; then
    echo "后端服务未运行"
else
    kill $PID
    echo "后端服务已停止 (PID: $PID)"
fi