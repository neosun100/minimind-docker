[English](README.md) | [简体中文](README_CN.md) | [繁體中文](README_TW.md) | [日本語](README_JP.md)

<div align="center">

# 🧠 MiniMind Docker

[![Docker](https://img.shields.io/badge/Docker-neosun%2Fminimind-blue?logo=docker)](https://hub.docker.com/r/neosun/minimind)
[![License](https://img.shields.io/badge/License-Apache%202.0-green.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python)](https://python.org)
[![CUDA](https://img.shields.io/badge/CUDA-12.1-green?logo=nvidia)](https://developer.nvidia.com/cuda-toolkit)

**MiniMind 大语言模型一键 Docker 部署，支持 UI、API 和 MCP**

[在线演示](https://minimind.aws.xin) · [API 文档](https://minimind.aws.xin/apidocs/) · [原项目](https://github.com/jingyaogong/minimind)

</div>

---

## ✨ 功能特性

- 🐳 **一键 Docker 部署** - 所有依赖打包，开箱即用
- 🎨 **现代化 Web UI** - 响应式设计，支持深色模式和多语言
- 🔌 **OpenAI 兼容 API** - 可直接替换现有应用
- 🤖 **MCP 集成** - 支持 AI Agent 工作流
- 🎮 **智能 GPU 管理** - 自动选择空闲 GPU，自动释放显存
- 📊 **实时流式输出** - 基于 SSE 的流式响应
- 🌍 **多语言界面** - 支持中文、英文、繁体中文、日文

---

## 🚀 快速开始

### Docker（推荐）

```bash
# 拉取并运行
docker run -d --gpus all -p 8998:8998 neosun/minimind:latest

# 访问地址
# UI 界面: http://localhost:8998
# API 接口: http://localhost:8998/v1/chat/completions
# API 文档: http://localhost:8998/apidocs/
```

### Docker Compose

```bash
git clone https://github.com/neosu/minimind-docker.git
cd minimind-docker
./start.sh
```

---

## 📦 安装部署

### 前置条件

- Docker 20.10+
- Docker Compose 2.0+
- NVIDIA GPU + CUDA 12.1+（可选，支持 CPU 运行）
- nvidia-container-toolkit（GPU 支持）

### 方式一：Docker Run

```bash
# 基础运行（CPU）
docker run -d -p 8998:8998 neosun/minimind:latest

# GPU 运行
docker run -d --gpus all -p 8998:8998 neosun/minimind:latest

# 自定义模型路径
docker run -d --gpus all -p 8998:8998 \
  -v /path/to/models:/app/models \
  -e MODEL_PATH=/app/models/MiniMind2 \
  neosun/minimind:latest
```

### 方式二：Docker Compose

```yaml
# docker-compose.yml
services:
  minimind:
    image: neosun/minimind:latest
    ports:
      - "8998:8998"
    environment:
      - NVIDIA_VISIBLE_DEVICES=0
      - GPU_IDLE_TIMEOUT=60
      - MODEL_PATH=MiniMind2-Small
    volumes:
      - /tmp/minimind:/app/uploads
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]
```

```bash
docker compose up -d
```

### 方式三：本地开发

```bash
# 克隆项目
git clone https://github.com/neosu/minimind-docker.git
cd minimind-docker

# 安装依赖
pip install -r requirements.txt

# 下载模型
python -c "from huggingface_hub import snapshot_download; snapshot_download('jingyaogong/MiniMind2-Small', local_dir='MiniMind2-Small')"

# 启动服务
python app.py
```

---

## ⚙️ 配置说明

### 环境变量

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `PORT` | `8998` | 服务端口 |
| `MODEL_PATH` | `MiniMind2-Small` | 模型路径或 HuggingFace ID |
| `GPU_IDLE_TIMEOUT` | `60` | GPU 空闲超时时间（秒） |
| `NVIDIA_VISIBLE_DEVICES` | `0` | GPU 设备 ID |
| `MAX_SEQ_LEN` | `8192` | 最大序列长度 |
| `TEMPERATURE` | `0.85` | 默认生成温度 |

### .env 示例

```bash
PORT=8998
GPU_IDLE_TIMEOUT=60
NVIDIA_VISIBLE_DEVICES=0
MODEL_PATH=MiniMind2-Small
```

---

## 📖 使用说明

### Web UI

访问 `http://localhost:8998` 进入交互式聊天界面。

**功能：**
- 可调参数（Temperature、Max Tokens、Top P）
- GPU 状态监控
- 一键释放显存
- 多语言支持（中/英/繁/日）
- 深色模式

### REST API

#### 聊天接口（OpenAI 兼容）

```bash
curl -X POST http://localhost:8998/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "minimind",
    "messages": [{"role": "user", "content": "你好！"}],
    "temperature": 0.7,
    "max_tokens": 512,
    "stream": false
  }'
```

#### 流式输出

```bash
curl -X POST http://localhost:8998/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "minimind",
    "messages": [{"role": "user", "content": "讲个故事"}],
    "stream": true
  }'
```

#### GPU 状态

```bash
# 查询状态
curl http://localhost:8998/api/gpu/status

# 释放显存
curl -X POST http://localhost:8998/api/gpu/offload
```

### MCP 集成

在 MCP 客户端中配置：

```json
{
  "mcpServers": {
    "minimind": {
      "command": "python",
      "args": ["mcp_server.py"],
      "env": {
        "MODEL_PATH": "MiniMind2-Small",
        "GPU_IDLE_TIMEOUT": "600"
      }
    }
  }
}
```

**可用工具：**
- `chat` - 单轮对话
- `multi_turn_chat` - 多轮对话
- `get_gpu_status` - 查询 GPU 状态
- `get_model_info` - 获取模型信息
- `release_gpu` - 释放 GPU 显存

详见 [MCP_GUIDE.md](MCP_GUIDE.md)。

---

## 🔌 API 参考

| 端点 | 方法 | 说明 |
|------|------|------|
| `/` | GET | Web UI |
| `/health` | GET | 健康检查 |
| `/api/gpu/status` | GET | GPU 状态 |
| `/api/gpu/offload` | POST | 释放显存 |
| `/v1/chat/completions` | POST | 聊天接口（OpenAI 兼容） |
| `/apidocs/` | GET | Swagger 文档 |

---

## 📁 项目结构

```
minimind-docker/
├── app.py              # 主应用（UI + API）
├── mcp_server.py       # MCP 服务器
├── Dockerfile          # Docker 构建文件
├── docker-compose.yml  # Docker Compose 配置
├── start.sh           # 一键启动脚本
├── requirements.txt    # Python 依赖
├── .env.example       # 环境变量模板
├── MCP_GUIDE.md       # MCP 文档
├── model/             # Tokenizer 文件
├── trainer/           # 训练脚本
└── scripts/           # 工具脚本
```

---

## 🛠️ 技术栈

- **框架**: Flask + FastMCP
- **模型**: MiniMind2（基于 Transformer 的 LLM）
- **GPU**: CUDA 12.1 + PyTorch 2.6
- **容器**: Docker + nvidia-container-toolkit
- **API**: OpenAI 兼容 REST API
- **文档**: Swagger/Flasgger

---

## 🤝 贡献指南

欢迎贡献！请随时提交 Pull Request。

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 提交 Pull Request

---

## 📝 更新日志

### v1.0.0 (2026-01-04)
- 🎉 首次发布
- 🐳 Docker 一体化部署
- 🎨 多语言 Web UI
- 🔌 OpenAI 兼容 API
- 🤖 MCP 集成
- 🎮 智能 GPU 管理

---

## 📄 许可证

本项目采用 Apache License 2.0 许可证 - 详见 [LICENSE](LICENSE) 文件。

基于 [MiniMind](https://github.com/jingyaogong/minimind)（作者：Jingyao Gong）。

---

## ⭐ Star History

[![Star History Chart](https://api.star-history.com/svg?repos=neosu/minimind-docker&type=Date)](https://star-history.com/#neosu/minimind-docker)

## 📱 关注公众号

<div align="center">

![公众号](https://img.aws.xin/uPic/扫码_搜索联合传播样式-标准色版.png)

</div>
