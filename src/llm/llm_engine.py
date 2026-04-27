"""
LLM引擎抽象基类

所有LLM实现必须继承此类，提供统一的调用接口。
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Dict, Optional, Generator


@dataclass
class LLMMessage:
    """统一的消息格式（OpenAI兼容）"""
    role: str  # "system" | "user" | "assistant"
    content: str


@dataclass
class LLMResponse:
    """LLM响应"""
    content: str
    usage: Optional[Dict] = None  # token用量
    model: str = ""
    finish_reason: str = ""


class LLMEngine(ABC):
    """LLM引擎抽象基类"""

    def __init__(self, api_key: str, model: str, base_url: Optional[str] = None):
        self.api_key = api_key
        self.model = model
        self.base_url = base_url
        self.name = "abstract"

    @abstractmethod
    def chat(self,
             messages: List[LLMMessage],
             temperature: float = 0.1,
             max_tokens: Optional[int] = None,
             response_format: Optional[Dict] = None) -> LLMResponse:
        """
        非流式对话

        Args:
            messages: 消息列表
            temperature: 温度（0-2）
            max_tokens: 最大输出token数
            response_format: 响应格式 {"type": "json_object"}

        Returns:
            LLMResponse: 包含content和usage
        """
        pass

    @abstractmethod
    def chat_stream(self,
                    messages: List[LLMMessage],
                    temperature: float = 0.1,
                    max_tokens: Optional[int] = None) -> Generator[str, None, None]:
        """
        流式对话

        Yields:
            str: 每个chunk的delta内容
        """
        pass

    @abstractmethod
    def is_available(self) -> bool:
        """检查引擎是否可用（简单连通性测试）"""
        pass

    def estimate_tokens(self, text: str) -> int:
        """
        估算token数（粗略计算）
        中文约1字=1token，英文约1词=1.3token
        """
        import re
        chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', text))
        english_words = len(re.findall(r'[a-zA-Z]+', text))
        return int(chinese_chars + english_words * 1.3 + len(text) * 0.1)
