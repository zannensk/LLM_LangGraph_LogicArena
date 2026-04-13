"""
LLM 工具封装（复用项目已有的 ollama 封装）
"""
import os
import sys
from typing import Optional, Dict, Any

# 尝试导入项目已有的 ollama 封装
try:
    # 从 DetectiveGame 导入
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "LLM_LangGraph_DetectiveGame"))
    from llm import ollama_generate as _ollama_generate, ollama_json as _ollama_json
    ollama_generate = _ollama_generate
    ollama_json = _ollama_json
except ImportError:
    # 如果导入失败，使用本地实现
    import requests
    import json
    import re
    
    OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
    OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3:8b")
    
    def ollama_generate(prompt: str, model: Optional[str] = None, options: Optional[Dict[str, Any]] = None) -> str:
        """调用 Ollama 生成文本"""
        url = f"{OLLAMA_HOST}/api/generate"
        payload = {
            "model": model or OLLAMA_MODEL,
            "prompt": prompt,
            "stream": False,
        }
        if options:
            payload["options"] = options
        try:
            resp = requests.post(url, json=payload, timeout=120)
            resp.raise_for_status()
            data = resp.json()
            return data.get("response", "").strip()
        except Exception as e:
            print(f"Ollama 调用失败: {e}")
            return ""
    
    def _extract_json(text: str) -> Optional[str]:
        """从文本中提取 JSON"""
        if not text:
            return None
        s = text.strip()
        if "```" in s:
            parts = s.split("```")
            for i in range(1, len(parts), 2):
                candidate = parts[i].strip()
                if "\n" in candidate:
                    first, rest = candidate.split("\n", 1)
                    if first.strip().isalpha():
                        candidate = rest
                candidate = candidate.strip()
                if candidate.startswith("{") and candidate.endswith("}"):
                    return candidate
        m = re.search(r"\{[\s\S]*\}", s)
        if m:
            return m.group(0)
        if s.startswith("{") and s.endswith("}"):
            return s
        return None
    
    def ollama_json(prompt: str, model: Optional[str] = None, options: Optional[Dict[str, Any]] = None) -> Any:
        """调用 Ollama 生成 JSON 格式响应"""
        base_opts = {"temperature": 0}
        if options:
            base_opts.update(options)
        completion = ollama_generate(prompt, model=model, options=base_opts)
        candidate = _extract_json(completion)
        if candidate:
            try:
                return json.loads(candidate)
            except Exception:
                pass
        strict_prompt = prompt + "\n\nIMPORTANT: Output ONLY valid JSON (no prose, no backticks)."
        completion2 = ollama_generate(strict_prompt, model=model, options=base_opts)
        candidate2 = _extract_json(completion2)
        if candidate2:
            try:
                return json.loads(candidate2)
            except Exception:
                pass
        try:
            return json.loads((completion2 or completion).strip())
        except Exception:
            return {}

