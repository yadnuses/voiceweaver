"""
DashScope (百炼) LLM引擎实现

支持模型:
- qwen-turbo / qwen-plus / qwen-max（剧本解析）
- qwen3-tts-instruct-flash（TTS）

API格式: OpenAI兼容模式
Base URL: https://dashscope.aliyuncs.com/compatible-mode/v1
"""

import requests
from typing import List, Optional, Dict, Generator

from .llm_engine import LLMEngine, LLMMessage, LLMResponse


class DashScopeLLM(LLMEngine):
    """百炼DashScope LLM引擎"""

    def __init__(self, api_key: str, model: str = "qwen-turbo"):
        super().__init__(api_key, model)
        self.name = f"dashscope-{model}"
        self.api_url = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"

    def chat(self,
             messages: List[LLMMessage],
             temperature: float = 0.1,
             max_tokens: Optional[int] = None,
             response_format: Optional[Dict] = None) -> LLMResponse:
        """非流式对话"""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": self.model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "temperature": temperature,
        }

        if max_tokens:
            payload["max_tokens"] = max_tokens
        if response_format:
            payload["response_format"] = response_format

        try:
            resp = requests.post(self.api_url, headers=headers, json=payload, timeout=120)
            resp.raise_for_status()
            data = resp.json()

            choice = data.get("choices", [{}])[0]
            content = choice.get("message", {}).get("content", "")
            usage = data.get("usage")
            finish_reason = choice.get("finish_reason", "")

            return LLMResponse(
                content=content,
                usage=usage,
                model=self.model,
                finish_reason=finish_reason
            )

        except requests.Timeout:
            raise RuntimeError("DashScope API请求超时")
        except requests.HTTPError as e:
            raise RuntimeError(f"DashScope API错误: {e.response.text}")
        except Exception as e:
            raise RuntimeError(f"DashScope调用失败: {str(e)}")

    def chat_stream(self,
                    messages: List[LLMMessage],
                    temperature: float = 0.1,
                    max_tokens: Optional[int] = None) -> Generator[str, None, None]:
        """流式对话"""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": self.model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "temperature": temperature,
            "stream": True,
        }

        if max_tokens:
            payload["max_tokens"] = max_tokens

        try:
            resp = requests.post(self.api_url, headers=headers, json=payload, timeout=120, stream=True)
            resp.raise_for_status()

            for line in resp.iter_lines():
                if line:
                    line = line.decode('utf-8')
                    if line.startswith('data: '):
                        data = line[6:]
                        if data == '[DONE]':
                            break
                        import json
                        try:
                            chunk = json.loads(data)
                            delta = chunk.get("choices", [{}])[0].get("delta", {}).get("content", "")
                            if delta:
                                yield delta
                        except json.JSONDecodeError:
                            continue

        except Exception as e:
            raise RuntimeError(f"DashScope流式调用失败: {str(e)}")

    def is_available(self) -> bool:
        """连通性测试"""
        try:
            resp = requests.get("https://dashscope.aliyuncs.com", timeout=5)
            return resp.status_code < 500
        except Exception:
            return False
