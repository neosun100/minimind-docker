"""
MiniMind All-in-One Server: UI + API + MCP
"""
import os
import gc
import json
import time
import threading
from queue import Queue
from threading import Thread, Lock
from typing import Optional, Dict, Any

import torch
from flask import Flask, request, jsonify, Response, render_template_string
from flask_cors import CORS
from flasgger import Swagger
from transformers import AutoTokenizer, AutoModelForCausalLM, TextStreamer

# GPU 管理器
class GPUManager:
    def __init__(self, idle_timeout: int = 60):
        self.model = None
        self.tokenizer = None
        self.lock = Lock()
        self.last_used = time.time()
        self.idle_timeout = idle_timeout
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self._start_monitor()

    def _start_monitor(self):
        def monitor():
            while True:
                time.sleep(30)
                with self.lock:
                    if self.model and (time.time() - self.last_used > self.idle_timeout):
                        self._offload()
        t = Thread(target=monitor, daemon=True)
        t.start()

    def _offload(self):
        if self.model:
            del self.model
            self.model = None
            gc.collect()
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
            print("🔄 GPU 显存已释放")

    def get_model(self, model_path: str):
        with self.lock:
            self.last_used = time.time()
            if self.model is None:
                print(f"📦 加载模型: {model_path}")
                self.tokenizer = AutoTokenizer.from_pretrained(model_path, trust_remote_code=True)
                self.model = AutoModelForCausalLM.from_pretrained(
                    model_path, trust_remote_code=True
                ).eval().to(self.device)
                params = sum(p.numel() for p in self.model.parameters()) / 1e6
                print(f"✅ 模型加载完成，参数量: {params:.2f}M")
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
                    "memory_used": f"{torch.cuda.memory_allocated()/1024**3:.2f}GB",
                    "memory_total": f"{torch.cuda.get_device_properties(0).total_memory/1024**3:.2f}GB"
                }
            return {
                "model_loaded": self.model is not None,
                "device": self.device,
                "gpu": gpu_info,
                "idle_seconds": int(time.time() - self.last_used) if self.model else None
            }

# 全局实例
gpu_manager = GPUManager(idle_timeout=int(os.environ.get("GPU_IDLE_TIMEOUT", 60)))
MODEL_PATH = os.environ.get("MODEL_PATH", "MiniMind2-Small")

app = Flask(__name__)
CORS(app)
swagger = Swagger(app, template={
    "info": {"title": "MiniMind API", "version": "1.0", "description": "MiniMind LLM API"},
    "basePath": "/"
})

# HTML UI 模板
HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>MiniMind Chat</title>
    <style>
        :root { --bg: #f5f5f5; --card: #fff; --text: #333; --primary: #4a90d9; --border: #ddd; }
        @media (prefers-color-scheme: dark) {
            :root { --bg: #1a1a2e; --card: #16213e; --text: #eee; --primary: #4a90d9; --border: #333; }
        }
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body { font-family: -apple-system, BlinkMacSystemFont, sans-serif; background: var(--bg); color: var(--text); min-height: 100vh; }
        .container { max-width: 900px; margin: 0 auto; padding: 20px; }
        header { text-align: center; padding: 20px 0; }
        header h1 { font-size: 2em; color: var(--primary); }
        header p { color: #888; margin-top: 5px; }
        .chat-box { background: var(--card); border-radius: 12px; padding: 20px; min-height: 400px; max-height: 60vh; overflow-y: auto; margin-bottom: 20px; border: 1px solid var(--border); }
        .message { margin: 10px 0; padding: 12px 16px; border-radius: 12px; max-width: 80%; word-wrap: break-word; white-space: pre-wrap; }
        .user { background: var(--primary); color: white; margin-left: auto; }
        .assistant { background: var(--border); }
        .input-area { display: flex; gap: 10px; }
        .input-area textarea { flex: 1; padding: 12px; border: 1px solid var(--border); border-radius: 8px; resize: none; font-size: 16px; background: var(--card); color: var(--text); }
        .input-area button { padding: 12px 24px; background: var(--primary); color: white; border: none; border-radius: 8px; cursor: pointer; font-size: 16px; }
        .input-area button:hover { opacity: 0.9; }
        .input-area button:disabled { opacity: 0.5; cursor: not-allowed; }
        .params { background: var(--card); border-radius: 12px; padding: 20px; margin-bottom: 20px; border: 1px solid var(--border); }
        .params h3 { margin-bottom: 15px; }
        .param-row { display: flex; flex-wrap: wrap; gap: 20px; }
        .param-item { flex: 1; min-width: 200px; }
        .param-item label { display: block; margin-bottom: 5px; font-size: 14px; }
        .param-item input, .param-item select { width: 100%; padding: 8px; border: 1px solid var(--border); border-radius: 6px; background: var(--bg); color: var(--text); }
        .gpu-status { background: var(--card); border-radius: 12px; padding: 15px 20px; margin-bottom: 20px; border: 1px solid var(--border); display: flex; justify-content: space-between; align-items: center; }
        .gpu-status button { padding: 8px 16px; background: #e74c3c; color: white; border: none; border-radius: 6px; cursor: pointer; }
        .lang-switch { position: absolute; top: 20px; right: 20px; }
        .lang-switch select { padding: 8px; border-radius: 6px; border: 1px solid var(--border); background: var(--card); color: var(--text); }
        .think-block { background: rgba(100,100,100,0.1); padding: 10px; border-radius: 8px; margin-bottom: 10px; font-style: italic; }
        .think-toggle { cursor: pointer; color: var(--primary); }
    </style>
</head>
<body>
    <div class="lang-switch">
        <select id="language" onchange="switchLang()">
            <option value="zh-CN">简体中文</option>
            <option value="en">English</option>
            <option value="zh-TW">繁體中文</option>
            <option value="ja">日本語</option>
        </select>
    </div>
    <div class="container">
        <header>
            <h1>🧠 MiniMind</h1>
            <p data-i18n="subtitle">轻量级大语言模型</p>
        </header>
        
        <div class="gpu-status">
            <span>GPU: <span id="gpu-status">-</span></span>
            <button onclick="offloadGPU()" data-i18n="release_gpu">释放显存</button>
        </div>
        
        <div class="params">
            <h3 data-i18n="params">参数设置</h3>
            <div class="param-row">
                <div class="param-item">
                    <label data-i18n="temperature">Temperature (随机性)</label>
                    <input type="range" id="temperature" min="0.1" max="1.5" step="0.05" value="0.85" oninput="this.nextElementSibling.value=this.value">
                    <output>0.85</output>
                </div>
                <div class="param-item">
                    <label data-i18n="max_tokens">Max Tokens (最大长度)</label>
                    <input type="number" id="max_tokens" value="2048" min="64" max="8192">
                </div>
                <div class="param-item">
                    <label data-i18n="top_p">Top P (采样阈值)</label>
                    <input type="range" id="top_p" min="0.1" max="1.0" step="0.05" value="0.85" oninput="this.nextElementSibling.value=this.value">
                    <output>0.85</output>
                </div>
            </div>
        </div>
        
        <div class="chat-box" id="chat-box"></div>
        
        <div class="input-area">
            <textarea id="input" rows="2" placeholder="输入消息..." onkeydown="if(event.key==='Enter'&&!event.shiftKey){event.preventDefault();sendMessage()}"></textarea>
            <button id="send-btn" onclick="sendMessage()" data-i18n="send">发送</button>
        </div>
    </div>
    
    <script>
        const i18n = {
            'zh-CN': { subtitle: '轻量级大语言模型', params: '参数设置', temperature: 'Temperature (随机性)', max_tokens: 'Max Tokens (最大长度)', top_p: 'Top P (采样阈值)', send: '发送', release_gpu: '释放显存', thinking: '思考中...' },
            'en': { subtitle: 'Lightweight LLM', params: 'Parameters', temperature: 'Temperature', max_tokens: 'Max Tokens', top_p: 'Top P', send: 'Send', release_gpu: 'Release GPU', thinking: 'Thinking...' },
            'zh-TW': { subtitle: '輕量級大語言模型', params: '參數設置', temperature: 'Temperature (隨機性)', max_tokens: 'Max Tokens (最大長度)', top_p: 'Top P (採樣閾值)', send: '發送', release_gpu: '釋放顯存', thinking: '思考中...' },
            'ja': { subtitle: '軽量大規模言語モデル', params: 'パラメータ', temperature: 'Temperature', max_tokens: 'Max Tokens', top_p: 'Top P', send: '送信', release_gpu: 'GPU解放', thinking: '考え中...' }
        };
        let currentLang = 'zh-CN';
        
        function switchLang() {
            currentLang = document.getElementById('language').value;
            document.querySelectorAll('[data-i18n]').forEach(el => {
                const key = el.getAttribute('data-i18n');
                if (i18n[currentLang][key]) el.textContent = i18n[currentLang][key];
            });
        }
        
        function updateGPUStatus() {
            fetch('/api/gpu/status').then(r => r.json()).then(data => {
                const status = data.model_loaded ? 
                    `✅ ${data.gpu?.device || 'CPU'} | ${data.gpu?.memory_used || '-'}` : 
                    '⏸️ 未加载';
                document.getElementById('gpu-status').textContent = status;
            }).catch(() => {
                document.getElementById('gpu-status').textContent = '❌ 错误';
            });
        }
        
        function offloadGPU() {
            fetch('/api/gpu/offload', {method: 'POST'}).then(() => updateGPUStatus());
        }
        
        function addMessage(role, content) {
            const box = document.getElementById('chat-box');
            const div = document.createElement('div');
            div.className = 'message ' + role;
            
            // 处理思考标签
            if (content.includes('<think>')) {
                content = content.replace(/<think>([\s\S]*?)<\/think>/g, 
                    '<details class="think-block"><summary class="think-toggle">💭 ' + i18n[currentLang].thinking + '</summary>$1</details>');
            }
            div.innerHTML = content;
            box.appendChild(div);
            box.scrollTop = box.scrollHeight;
            return div;
        }
        
        async function sendMessage() {
            const input = document.getElementById('input');
            const btn = document.getElementById('send-btn');
            const msg = input.value.trim();
            if (!msg) return;
            
            addMessage('user', msg);
            input.value = '';
            btn.disabled = true;
            
            const assistantDiv = addMessage('assistant', '');
            
            try {
                const response = await fetch('/v1/chat/completions', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({
                        model: 'minimind',
                        messages: [{role: 'user', content: msg}],
                        temperature: parseFloat(document.getElementById('temperature').value),
                        max_tokens: parseInt(document.getElementById('max_tokens').value),
                        top_p: parseFloat(document.getElementById('top_p').value),
                        stream: true
                    })
                });
                
                const reader = response.body.getReader();
                const decoder = new TextDecoder();
                let content = '';
                
                while (true) {
                    const {done, value} = await reader.read();
                    if (done) break;
                    
                    const chunk = decoder.decode(value);
                    const lines = chunk.split('\\n').filter(l => l.startsWith('data: '));
                    
                    for (const line of lines) {
                        const data = line.slice(6);
                        if (data === '[DONE]') continue;
                        try {
                            const json = JSON.parse(data);
                            const delta = json.choices?.[0]?.delta?.content || '';
                            content += delta;
                            let displayContent = content;
                            if (displayContent.includes('<think>')) {
                                displayContent = displayContent.replace(/<think>([\s\S]*?)<\/think>/g, 
                                    '<details class="think-block" open><summary class="think-toggle">💭</summary>$1</details>');
                                displayContent = displayContent.replace(/<think>([\s\S]*)$/g, 
                                    '<details class="think-block" open><summary class="think-toggle">💭</summary>$1</details>');
                            }
                            assistantDiv.innerHTML = displayContent;
                        } catch {}
                    }
                }
            } catch (e) {
                assistantDiv.textContent = '❌ 错误: ' + e.message;
            }
            
            btn.disabled = false;
            updateGPUStatus();
        }
        
        updateGPUStatus();
        setInterval(updateGPUStatus, 10000);
    </script>
</body>
</html>
'''

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/health')
def health():
    """健康检查
    ---
    responses:
      200:
        description: 服务正常
    """
    return jsonify({"status": "ok", "model": MODEL_PATH})

@app.route('/api/gpu/status')
def gpu_status():
    """获取GPU状态
    ---
    responses:
      200:
        description: GPU状态信息
    """
    return jsonify(gpu_manager.get_status())

@app.route('/api/gpu/offload', methods=['POST'])
def gpu_offload():
    """释放GPU显存
    ---
    responses:
      200:
        description: 显存已释放
    """
    gpu_manager.force_offload()
    return jsonify({"status": "offloaded"})

class CustomStreamer(TextStreamer):
    def __init__(self, tokenizer, queue):
        super().__init__(tokenizer, skip_prompt=True, skip_special_tokens=True)
        self.queue = queue

    def on_finalized_text(self, text: str, stream_end: bool = False):
        self.queue.put(text)
        if stream_end:
            self.queue.put(None)

@app.route('/v1/chat/completions', methods=['POST'])
def chat_completions():
    """OpenAI兼容的聊天接口
    ---
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          properties:
            model:
              type: string
              default: minimind
            messages:
              type: array
              items:
                type: object
                properties:
                  role:
                    type: string
                  content:
                    type: string
            temperature:
              type: number
              default: 0.85
            max_tokens:
              type: integer
              default: 2048
            top_p:
              type: number
              default: 0.85
            stream:
              type: boolean
              default: false
    responses:
      200:
        description: 聊天响应
    """
    data = request.json
    messages = data.get('messages', [])
    temperature = data.get('temperature', 0.85)
    max_tokens = data.get('max_tokens', 2048)
    top_p = data.get('top_p', 0.85)
    stream = data.get('stream', False)
    
    model, tokenizer = gpu_manager.get_model(MODEL_PATH)
    
    prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    inputs = tokenizer(prompt, return_tensors="pt", truncation=True).to(gpu_manager.device)
    
    if stream:
        def generate():
            queue = Queue()
            streamer = CustomStreamer(tokenizer, queue)
            
            def _gen():
                model.generate(
                    inputs.input_ids,
                    max_new_tokens=max_tokens,
                    do_sample=True,
                    temperature=temperature,
                    top_p=top_p,
                    attention_mask=inputs.attention_mask,
                    pad_token_id=tokenizer.pad_token_id,
                    eos_token_id=tokenizer.eos_token_id,
                    streamer=streamer
                )
            Thread(target=_gen).start()
            
            while True:
                text = queue.get()
                if text is None:
                    yield f"data: {json.dumps({'choices': [{'delta': {}, 'finish_reason': 'stop'}]})}\n\n"
                    break
                yield f"data: {json.dumps({'choices': [{'delta': {'content': text}}]})}\n\n"
        
        return Response(generate(), mimetype='text/event-stream')
    else:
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
        answer = tokenizer.decode(generated[0][inputs.input_ids.shape[1]:], skip_special_tokens=True)
        return jsonify({
            "id": f"chatcmpl-{int(time.time())}",
            "object": "chat.completion",
            "created": int(time.time()),
            "model": "minimind",
            "choices": [{"index": 0, "message": {"role": "assistant", "content": answer}, "finish_reason": "stop"}]
        })

if __name__ == '__main__':
    print("🚀 MiniMind Server 启动中...")
    print(f"📍 UI: http://0.0.0.0:8998")
    print(f"📍 API Docs: http://0.0.0.0:8998/docs")
    print(f"📍 模型: {MODEL_PATH}")
    app.run(host='0.0.0.0', port=8998, threaded=True)
