[English](README.md) | [简体中文](README_CN.md) | [繁體中文](README_TW.md) | [日本語](README_JP.md)

<div align="center">

# 🧠 MiniMind Docker

[![Docker](https://img.shields.io/badge/Docker-neosun%2Fminimind-blue?logo=docker)](https://hub.docker.com/r/neosun/minimind)
[![License](https://img.shields.io/badge/License-Apache%202.0-green.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python)](https://python.org)
[![CUDA](https://img.shields.io/badge/CUDA-12.1-green?logo=nvidia)](https://developer.nvidia.com/cuda-toolkit)

**MiniMind LLM のワンクリック Docker デプロイ - UI、API、MCP 対応**

[ライブデモ](https://minimind.aws.xin) · [API ドキュメント](https://minimind.aws.xin/apidocs/) · [オリジナルプロジェクト](https://github.com/jingyaogong/minimind)

</div>

---

## ✨ 機能

- 🐳 **ワンクリック Docker デプロイ** - すべての依存関係を含み、すぐに実行可能
- 🎨 **モダンな Web UI** - レスポンシブデザイン、ダークモード、多言語対応
- 🔌 **OpenAI 互換 API** - 既存アプリケーションの置き換えが可能
- 🤖 **MCP 統合** - AI エージェントワークフロー対応
- 🎮 **スマート GPU 管理** - アイドル GPU の自動選択、メモリの自動解放
- 📊 **リアルタイムストリーミング** - SSE ベースのストリーミングレスポンス
- 🌍 **多言語 UI** - 英語、簡体字中国語、繁体字中国語、日本語

---

## 🚀 クイックスタート

### Docker（推奨）

```bash
# プルして実行
docker run -d --gpus all -p 8998:8998 neosun/minimind:latest

# アクセス
# UI: http://localhost:8998
# API: http://localhost:8998/v1/chat/completions
# ドキュメント: http://localhost:8998/apidocs/
```

### Docker Compose

```bash
git clone https://github.com/neosu/minimind-docker.git
cd minimind-docker
./start.sh
```

---

## 📦 インストール

### 前提条件

- Docker 20.10+
- Docker Compose 2.0+
- NVIDIA GPU + CUDA 12.1+（オプション、CPU でも動作可能）
- nvidia-container-toolkit（GPU サポート用）

### 方法1：Docker Run

```bash
# 基本実行（CPU）
docker run -d -p 8998:8998 neosun/minimind:latest

# GPU 実行
docker run -d --gpus all -p 8998:8998 neosun/minimind:latest

# カスタムモデルパス
docker run -d --gpus all -p 8998:8998 \
  -v /path/to/models:/app/models \
  -e MODEL_PATH=/app/models/MiniMind2 \
  neosun/minimind:latest
```

### 方法2：Docker Compose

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

### 方法3：ローカル開発

```bash
# クローン
git clone https://github.com/neosu/minimind-docker.git
cd minimind-docker

# 依存関係のインストール
pip install -r requirements.txt

# モデルのダウンロード
python -c "from huggingface_hub import snapshot_download; snapshot_download('jingyaogong/MiniMind2-Small', local_dir='MiniMind2-Small')"

# 実行
python app.py
```

---

## ⚙️ 設定

### 環境変数

| 変数 | デフォルト | 説明 |
|------|------------|------|
| `PORT` | `8998` | サーバーポート |
| `MODEL_PATH` | `MiniMind2-Small` | モデルパスまたは HuggingFace ID |
| `GPU_IDLE_TIMEOUT` | `60` | GPU メモリ自動解放までの秒数 |
| `NVIDIA_VISIBLE_DEVICES` | `0` | GPU デバイス ID |
| `MAX_SEQ_LEN` | `8192` | 最大シーケンス長 |
| `TEMPERATURE` | `0.85` | デフォルト生成温度 |

### .env 例

```bash
PORT=8998
GPU_IDLE_TIMEOUT=60
NVIDIA_VISIBLE_DEVICES=0
MODEL_PATH=MiniMind2-Small
```

---

## 📖 使用方法

### Web UI

`http://localhost:8998` にアクセスしてインタラクティブなチャットインターフェースを使用。

**機能：**
- 調整可能なパラメータ（Temperature、Max Tokens、Top P）
- GPU ステータス監視
- ワンクリック GPU メモリ解放
- 多言語サポート（英/中/繁/日）
- ダークモード

### REST API

#### チャット API（OpenAI 互換）

```bash
curl -X POST http://localhost:8998/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "minimind",
    "messages": [{"role": "user", "content": "こんにちは！"}],
    "temperature": 0.7,
    "max_tokens": 512,
    "stream": false
  }'
```

#### ストリーミングレスポンス

```bash
curl -X POST http://localhost:8998/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "minimind",
    "messages": [{"role": "user", "content": "物語を聞かせて"}],
    "stream": true
  }'
```

#### GPU ステータス

```bash
# ステータス確認
curl http://localhost:8998/api/gpu/status

# GPU メモリ解放
curl -X POST http://localhost:8998/api/gpu/offload
```

### MCP 統合

MCP クライアントで設定：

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

**利用可能なツール：**
- `chat` - シングルターン会話
- `multi_turn_chat` - マルチターン会話
- `get_gpu_status` - GPU ステータス取得
- `get_model_info` - モデル情報取得
- `release_gpu` - GPU メモリ解放

詳細は [MCP_GUIDE.md](MCP_GUIDE.md) を参照。

---

## 🔌 API リファレンス

| エンドポイント | メソッド | 説明 |
|----------------|----------|------|
| `/` | GET | Web UI |
| `/health` | GET | ヘルスチェック |
| `/api/gpu/status` | GET | GPU ステータス |
| `/api/gpu/offload` | POST | GPU メモリ解放 |
| `/v1/chat/completions` | POST | チャット API（OpenAI 互換） |
| `/apidocs/` | GET | Swagger ドキュメント |

---

## 📁 プロジェクト構造

```
minimind-docker/
├── app.py              # メインアプリケーション（UI + API）
├── mcp_server.py       # MCP サーバー
├── Dockerfile          # Docker ビルドファイル
├── docker-compose.yml  # Docker Compose 設定
├── start.sh           # ワンクリック起動スクリプト
├── requirements.txt    # Python 依存関係
├── .env.example       # 環境変数テンプレート
├── MCP_GUIDE.md       # MCP ドキュメント
├── model/             # Tokenizer ファイル
├── trainer/           # トレーニングスクリプト
└── scripts/           # ユーティリティスクリプト
```

---

## 🛠️ 技術スタック

- **フレームワーク**: Flask + FastMCP
- **モデル**: MiniMind2（Transformer ベース LLM）
- **GPU**: CUDA 12.1 + PyTorch 2.6
- **コンテナ**: Docker + nvidia-container-toolkit
- **API**: OpenAI 互換 REST API
- **ドキュメント**: Swagger/Flasgger

---

## 🤝 コントリビューション

コントリビューションを歓迎します！お気軽に Pull Request を提出してください。

1. リポジトリをフォーク
2. フィーチャーブランチを作成 (`git checkout -b feature/AmazingFeature`)
3. 変更をコミット (`git commit -m 'Add some AmazingFeature'`)
4. ブランチにプッシュ (`git push origin feature/AmazingFeature`)
5. Pull Request を作成

---

## 📝 変更履歴

### v1.0.0 (2026-01-04)
- 🎉 初回リリース
- 🐳 Docker オールインワンデプロイ
- 🎨 多言語 Web UI
- 🔌 OpenAI 互換 API
- 🤖 MCP 統合
- 🎮 スマート GPU 管理

---

## 📄 ライセンス

このプロジェクトは Apache License 2.0 の下でライセンスされています - 詳細は [LICENSE](LICENSE) ファイルを参照。

[MiniMind](https://github.com/jingyaogong/minimind)（作者：Jingyao Gong）をベースにしています。

---

## ⭐ Star History

[![Star History Chart](https://api.star-history.com/svg?repos=neosu/minimind-docker&type=Date)](https://star-history.com/#neosu/minimind-docker)

## 📱 フォローする

<div align="center">

![WeChat](https://img.aws.xin/uPic/扫码_搜索联合传播样式-标准色版.png)

</div>
