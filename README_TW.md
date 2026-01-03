[English](README.md) | [简体中文](README_CN.md) | [繁體中文](README_TW.md) | [日本語](README_JP.md)

<div align="center">

# 🧠 MiniMind Docker

[![Docker](https://img.shields.io/badge/Docker-neosun%2Fminimind-blue?logo=docker)](https://hub.docker.com/r/neosun/minimind)
[![License](https://img.shields.io/badge/License-Apache%202.0-green.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python)](https://python.org)
[![CUDA](https://img.shields.io/badge/CUDA-12.1-green?logo=nvidia)](https://developer.nvidia.com/cuda-toolkit)

**MiniMind 大語言模型一鍵 Docker 部署，支援 UI、API 和 MCP**

[線上演示](https://minimind.aws.xin) · [API 文件](https://minimind.aws.xin/apidocs/) · [原專案](https://github.com/jingyaogong/minimind)

</div>

---

## ✨ 功能特性

- 🐳 **一鍵 Docker 部署** - 所有依賴打包，開箱即用
- 🎨 **現代化 Web UI** - 響應式設計，支援深色模式和多語言
- 🔌 **OpenAI 相容 API** - 可直接替換現有應用
- 🤖 **MCP 整合** - 支援 AI Agent 工作流
- 🎮 **智慧 GPU 管理** - 自動選擇空閒 GPU，自動釋放顯存
- 📊 **即時串流輸出** - 基於 SSE 的串流回應
- 🌍 **多語言介面** - 支援中文、英文、繁體中文、日文

---

## 🚀 快速開始

### Docker（推薦）

```bash
# 拉取並執行
docker run -d --gpus all -p 8998:8998 neosun/minimind:latest

# 存取位址
# UI 介面: http://localhost:8998
# API 介面: http://localhost:8998/v1/chat/completions
# API 文件: http://localhost:8998/apidocs/
```

### Docker Compose

```bash
git clone https://github.com/neosu/minimind-docker.git
cd minimind-docker
./start.sh
```

---

## 📦 安裝部署

### 前置條件

- Docker 20.10+
- Docker Compose 2.0+
- NVIDIA GPU + CUDA 12.1+（可選，支援 CPU 執行）
- nvidia-container-toolkit（GPU 支援）

### 方式一：Docker Run

```bash
# 基礎執行（CPU）
docker run -d -p 8998:8998 neosun/minimind:latest

# GPU 執行
docker run -d --gpus all -p 8998:8998 neosun/minimind:latest

# 自訂模型路徑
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

### 方式三：本地開發

```bash
# 複製專案
git clone https://github.com/neosu/minimind-docker.git
cd minimind-docker

# 安裝依賴
pip install -r requirements.txt

# 下載模型
python -c "from huggingface_hub import snapshot_download; snapshot_download('jingyaogong/MiniMind2-Small', local_dir='MiniMind2-Small')"

# 啟動服務
python app.py
```

---

## ⚙️ 設定說明

### 環境變數

| 變數 | 預設值 | 說明 |
|------|--------|------|
| `PORT` | `8998` | 服務埠號 |
| `MODEL_PATH` | `MiniMind2-Small` | 模型路徑或 HuggingFace ID |
| `GPU_IDLE_TIMEOUT` | `60` | GPU 閒置逾時時間（秒） |
| `NVIDIA_VISIBLE_DEVICES` | `0` | GPU 裝置 ID |
| `MAX_SEQ_LEN` | `8192` | 最大序列長度 |
| `TEMPERATURE` | `0.85` | 預設生成溫度 |

### .env 範例

```bash
PORT=8998
GPU_IDLE_TIMEOUT=60
NVIDIA_VISIBLE_DEVICES=0
MODEL_PATH=MiniMind2-Small
```

---

## 📖 使用說明

### Web UI

存取 `http://localhost:8998` 進入互動式聊天介面。

**功能：**
- 可調參數（Temperature、Max Tokens、Top P）
- GPU 狀態監控
- 一鍵釋放顯存
- 多語言支援（中/英/繁/日）
- 深色模式

### REST API

#### 聊天介面（OpenAI 相容）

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

#### 串流輸出

```bash
curl -X POST http://localhost:8998/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "minimind",
    "messages": [{"role": "user", "content": "講個故事"}],
    "stream": true
  }'
```

#### GPU 狀態

```bash
# 查詢狀態
curl http://localhost:8998/api/gpu/status

# 釋放顯存
curl -X POST http://localhost:8998/api/gpu/offload
```

### MCP 整合

在 MCP 客戶端中設定：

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
- `chat` - 單輪對話
- `multi_turn_chat` - 多輪對話
- `get_gpu_status` - 查詢 GPU 狀態
- `get_model_info` - 取得模型資訊
- `release_gpu` - 釋放 GPU 顯存

詳見 [MCP_GUIDE.md](MCP_GUIDE.md)。

---

## 🔌 API 參考

| 端點 | 方法 | 說明 |
|------|------|------|
| `/` | GET | Web UI |
| `/health` | GET | 健康檢查 |
| `/api/gpu/status` | GET | GPU 狀態 |
| `/api/gpu/offload` | POST | 釋放顯存 |
| `/v1/chat/completions` | POST | 聊天介面（OpenAI 相容） |
| `/apidocs/` | GET | Swagger 文件 |

---

## 📁 專案結構

```
minimind-docker/
├── app.py              # 主應用（UI + API）
├── mcp_server.py       # MCP 伺服器
├── Dockerfile          # Docker 建置檔案
├── docker-compose.yml  # Docker Compose 設定
├── start.sh           # 一鍵啟動腳本
├── requirements.txt    # Python 依賴
├── .env.example       # 環境變數範本
├── MCP_GUIDE.md       # MCP 文件
├── model/             # Tokenizer 檔案
├── trainer/           # 訓練腳本
└── scripts/           # 工具腳本
```

---

## 🛠️ 技術棧

- **框架**: Flask + FastMCP
- **模型**: MiniMind2（基於 Transformer 的 LLM）
- **GPU**: CUDA 12.1 + PyTorch 2.6
- **容器**: Docker + nvidia-container-toolkit
- **API**: OpenAI 相容 REST API
- **文件**: Swagger/Flasgger

---

## 🤝 貢獻指南

歡迎貢獻！請隨時提交 Pull Request。

1. Fork 本倉庫
2. 建立特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 提交 Pull Request

---

## 📝 更新日誌

### v1.0.0 (2026-01-04)
- 🎉 首次發布
- 🐳 Docker 一體化部署
- 🎨 多語言 Web UI
- 🔌 OpenAI 相容 API
- 🤖 MCP 整合
- 🎮 智慧 GPU 管理

---

## 📄 授權條款

本專案採用 Apache License 2.0 授權條款 - 詳見 [LICENSE](LICENSE) 檔案。

基於 [MiniMind](https://github.com/jingyaogong/minimind)（作者：Jingyao Gong）。

---

## ⭐ Star History

[![Star History Chart](https://api.star-history.com/svg?repos=neosu/minimind-docker&type=Date)](https://star-history.com/#neosu/minimind-docker)

## 📱 關注公眾號

<div align="center">

![公眾號](https://img.aws.xin/uPic/扫码_搜索联合传播样式-标准色版.png)

</div>
