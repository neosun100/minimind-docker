# MiniMind MCP 使用指南

## 概述

MiniMind 提供 MCP (Model Context Protocol) 接口，支持程序化访问模型功能。

## 配置

在 MCP 客户端配置文件中添加：

```json
{
  "mcpServers": {
    "minimind": {
      "command": "python",
      "args": ["mcp_server.py"],
      "cwd": "/path/to/minimind",
      "env": {
        "MODEL_PATH": "MiniMind2-Small",
        "GPU_IDLE_TIMEOUT": "600"
      }
    }
  }
}
```

## 可用工具

### 1. chat - 单轮对话

与模型进行单轮对话。

**参数：**
| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| message | string | 必填 | 用户消息 |
| temperature | float | 0.85 | 生成温度 (0.1-1.5) |
| max_tokens | int | 2048 | 最大生成长度 |
| top_p | float | 0.85 | 采样阈值 |
| system_prompt | string | None | 系统提示词 |

**示例：**
```python
result = await mcp_client.call_tool("chat", {
    "message": "什么是机器学习？",
    "temperature": 0.7,
    "max_tokens": 1024
})
```

### 2. multi_turn_chat - 多轮对话

支持上下文的多轮对话。

**参数：**
| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| messages | list | 必填 | 对话历史 |
| temperature | float | 0.85 | 生成温度 |
| max_tokens | int | 2048 | 最大生成长度 |
| top_p | float | 0.85 | 采样阈值 |

**示例：**
```python
result = await mcp_client.call_tool("multi_turn_chat", {
    "messages": [
        {"role": "user", "content": "你好"},
        {"role": "assistant", "content": "你好！有什么可以帮助你的？"},
        {"role": "user", "content": "介绍一下你自己"}
    ]
})
```

### 3. get_gpu_status - 获取 GPU 状态

查询当前 GPU 使用情况。

**返回：**
```json
{
  "model_loaded": true,
  "model_path": "MiniMind2-Small",
  "device": "cuda",
  "gpu": {
    "device": "NVIDIA L40S",
    "memory_used_gb": 1.5,
    "memory_total_gb": 46.0
  },
  "idle_seconds": 30
}
```

### 4. release_gpu - 释放 GPU 显存

卸载模型，释放 GPU 显存。

**示例：**
```python
result = await mcp_client.call_tool("release_gpu", {})
# {"status": "success", "message": "GPU memory released"}
```

### 5. get_model_info - 获取模型信息

查询模型配置和参数信息。

**返回：**
```json
{
  "model_path": "MiniMind2-Small",
  "device": "cuda",
  "loaded": true,
  "parameters_million": 26.0,
  "config": {
    "hidden_size": 512,
    "num_hidden_layers": 8,
    "vocab_size": 6400
  }
}
```

## 与 API 的区别

| 特性 | MCP | REST API |
|------|-----|----------|
| 协议 | stdio/SSE | HTTP |
| 适用场景 | AI Agent 集成 | Web 应用 |
| 流式输出 | 支持 | 支持 |
| 类型安全 | 强类型 | JSON Schema |

## 环境变量

| 变量 | 默认值 | 说明 |
|------|--------|------|
| MODEL_PATH | MiniMind2-Small | 模型路径 |
| GPU_IDLE_TIMEOUT | 600 | GPU 空闲超时（秒） |
| CUDA_VISIBLE_DEVICES | 0 | 使用的 GPU ID |
