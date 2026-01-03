#!/bin/bash
set -e

echo "🚀 MiniMind Docker 启动脚本"

# 检查 nvidia-docker
if ! command -v nvidia-smi &> /dev/null; then
    echo "❌ nvidia-smi 未找到，请确保安装了 NVIDIA 驱动"
    exit 1
fi

# 自动选择显存占用最少的 GPU
GPU_ID=$(nvidia-smi --query-gpu=index,memory.used --format=csv,noheader,nounits | \
         sort -t',' -k2 -n | head -1 | cut -d',' -f1 | tr -d ' ')
export NVIDIA_VISIBLE_DEVICES=$GPU_ID
echo "✅ 选择 GPU $GPU_ID (显存占用最少)"

# 创建必要目录
mkdir -p /tmp/minimind

# 复制 .env 文件
[ ! -f .env ] && cp .env.example .env

# 更新 .env 中的 GPU ID
sed -i "s/NVIDIA_VISIBLE_DEVICES=.*/NVIDIA_VISIBLE_DEVICES=$GPU_ID/" .env

# 启动服务
docker compose up -d --build

echo ""
echo "✅ MiniMind 服务已启动"
echo "📍 UI 界面: http://0.0.0.0:${PORT:-8998}"
echo "📍 API 文档: http://0.0.0.0:${PORT:-8998}/docs"
echo "📍 健康检查: http://0.0.0.0:${PORT:-8998}/health"
echo ""
echo "📝 查看日志: docker compose logs -f"
echo "🛑 停止服务: docker compose down"
