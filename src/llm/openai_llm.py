"""
OpenAI兼容LLM引擎实现

支持任何OpenAI API格式的服务:
- OpenAI官方 (gpt-4, gpt-3.5-turbo)
- Azure OpenAI
- 第三方兼容服务
- 本地Ollama (通过OpenAI兼容模式)

使用方式:
    llm = OpenAILLM(api_key="sk-xxx", model="gpt-4", base_url="https://api.openai.com/v1")
    # 或本地Ollama:
    llm = OpenAILLM(api_key="ollama", model="llama3", base_url="http://localhost:11434/v1")
"""

import requests
from typing import List, Optional, Dict, Generator

from .llm_engine import LLMEngine, LLMMessage, LLMResponse


class OpenAILLM(LLMEngine):
    """OpenAI兼容LLM引擎"""

    def __init__(self, api_key: str, model: str = "gpt-4", base_url: Optional[str] = None):
        base = base_url or "https://api.openai.com/v1"
        super().__init__(api_key, model, base)
        self.name = f"openai-{model}"
        self.api_url = f"{base.rstrip('/')}/chat/completions"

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
            raise RuntimeError("OpenAI API请求超时")
        except requests.HTTPError as e:
            raise RuntimeError(f"OpenAI API错误: {e.response.text}")
        except Exception as e:
            raise RuntimeError(f"OpenAI调用失败: {str(e)}")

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
            raise RuntimeError(f"OpenAI流式调用失败: {str(e)}")

    def is_available(self) -> bool:
        """连通性测试"""
        try:
            base = self.base_url or "https://api.openai.com"
            resp = requests.get(base, timeout=5)
            return resp.status_code < 500
        except Exception:
            return False
