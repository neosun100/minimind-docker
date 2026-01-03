"""
MiniMind MCP Server
Model Context Protocol 接口
"""
import os
import sys
import gc
import time
import threading
from typing import Optional, Dict, Any

import torch
from fastmcp import FastMCP
from transformers import AutoTokenizer, AutoModelForCausalLM

# GPU 管理器（与 app.py 共享逻辑）
class GPUManager:
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._init()
        return cls._instance
    
    def _init(self):
        self.model = None
        self.tokenizer = None
        self.lock = threading.Lock()
        self.last_used = time.time()
        self.idle_timeout = int(os.environ.get("GPU_IDLE_TIMEOUT", 600))
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.model_path = os.environ.get("MODEL_PATH", "MiniMind2-Small")
        self._start_monitor()
    
    def _start_monitor(self):
        def monitor():
            while True:
                time.sleep(60)
                with self.lock:
                    if self.model and (time.time() - self.last_used > self.idle_timeout):
                        self._offload()
        t = threading.Thread(target=monitor, daemon=True)
        t.start()
    
    def _offload(self):
        if self.model:
            del self.model
            self.model = None
            gc.collect()
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
    
    def get_model(self):
        with self.lock:
            self.last_used = time.time()
            if self.model is None:
                self.tokenizer = AutoTokenizer.from_pretrained(self.model_path, trust_remote_code=True)
                self.model = AutoModelForCausalLM.from_pretrained(
                    self.model_path, trust_remote_code=True
                ).eval().to(self.device)
            return self.model, self.tokenizer
    
    def force_offload(self):
        with self.lock:
            self._offload()
    
    def get_status(self) -> Dict[str, Any]:
        with self.lock:
            gpu_info = {}
            if torch.cuda.is_available():
                gpu_info = {
                    "device": torch.cuda.get_device_name(0),
                    "memory_used_gb": round(torch.cuda.memory_allocated() / 1024**3, 2),
                    "memory_total_gb": round(torch.cuda.get_device_properties(0).total_memory / 1024**3, 2)
                }
            return {
                "model_loaded": self.model is not None,
                "model_path": self.model_path,
                "device": self.device,
                "gpu": gpu_info,
                "idle_seconds": int(time.time() - self.last_used) if self.model else None
            }

gpu_manager = GPUManager()
mcp = FastMCP("MiniMind")

@mcp.tool()
def chat(
    message: str,
    temperature: float = 0.85,
    max_tokens: int = 2048,
    top_p: float = 0.85,
    system_prompt: Optional[str] = None
) -> Dict[str, Any]:
    """
    与 MiniMind 模型对话
    
    Args:
        message: 用户消息
        temperature: 生成温度，控制随机性 (0.1-1.5)
        max_tokens: 最大生成长度 (64-8192)
        top_p: nucleus 采样阈值 (0.1-1.0)
        system_prompt: 可选的系统提示词
    
    Returns:
        包含模型回复的字典
    """
    try:
        model, tokenizer = gpu_manager.get_model()
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": message})
        
        prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        inputs = tokenizer(prompt, return_tensors="pt", truncation=True).to(gpu_manager.device)
        
        with torch.no_grad():
            generated = model.generate(
                inputs.input_ids,
                max_new_tokens=max_tokens,
                do_sample=True,
                temperature=temperature,
                top_p=top_p,
                attention_mask=inputs.attention_mask,
                pad_token_id=tokenizer.pad_token_id,
                eos_token_id=tokenizer.eos_token_id
            )
        
        response = tokenizer.decode(generated[0][inputs.input_ids.shape[1]:], skip_special_tokens=True)
        
        return {
            "status": "success",
            "response": response,
            "model": gpu_manager.model_path
        }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e)
        }

@mcp.tool()
def multi_turn_chat(
    messages: list,
    temperature: float = 0.85,
    max_tokens: int = 2048,
    top_p: float = 0.85
) -> Dict[str, Any]:
    """
    多轮对话
    
    Args:
        messages: 对话历史，格式为 [{"role": "user/assistant", "content": "..."}]
        temperature: 生成温度
        max_tokens: 最大生成长度
        top_p: nucleus 采样阈值
    
    Returns:
        包含模型回复的字典
    """
    try:
        model, tokenizer = gpu_manager.get_model()
        
        prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        inputs = tokenizer(prompt, return_tensors="pt", truncation=True).to(gpu_manager.device)
        
        with torch.no_grad():
            generated = model.generate(
                inputs.input_ids,
                max_new_tokens=max_tokens,
                do_sample=True,
                temperature=temperature,
                top_p=top_p,
                attention_mask=inputs.attention_mask,
                pad_token_id=tokenizer.pad_token_id,
                eos_token_id=tokenizer.eos_token_id
            )
        
        response = tokenizer.decode(generated[0][inputs.input_ids.shape[1]:], skip_special_tokens=True)
        
        return {
            "status": "success",
            "response": response
        }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e)
        }

@mcp.tool()
def get_gpu_status() -> Dict[str, Any]:
    """
    获取 GPU 状态信息
    
    Returns:
        GPU 状态字典，包含设备信息、显存使用等
    """
    return gpu_manager.get_status()

@mcp.tool()
def release_gpu() -> Dict[str, str]:
    """
    释放 GPU 显存，卸载模型
    
    Returns:
        操作结果
    """
    gpu_manager.force_offload()
    return {"status": "success", "message": "GPU memory released"}

@mcp.tool()
def get_model_info() -> Dict[str, Any]:
    """
    获取模型信息
    
    Returns:
        模型配置和参数信息
    """
    status = gpu_manager.get_status()
    info = {
        "model_path": gpu_manager.model_path,
        "device": gpu_manager.device,
        "loaded": status["model_loaded"]
    }
    
    if status["model_loaded"]:
        model, _ = gpu_manager.get_model()
        info["parameters_million"] = round(sum(p.numel() for p in model.parameters()) / 1e6, 2)
        if hasattr(model, 'config'):
            config = model.config
            info["config"] = {
                "hidden_size": getattr(config, 'hidden_size', None),
                "num_hidden_layers": getattr(config, 'num_hidden_layers', None),
                "vocab_size": getattr(config, 'vocab_size', None)
            }
    
    return info

if __name__ == "__main__":
    mcp.run()
