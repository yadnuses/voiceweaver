"""
LLM引擎抽象层 —— 支持多厂商LLM接入

设计原则:
- 统一的OpenAI格式messages接口
- 可插拔的引擎实现
- 自动回退机制
- 预留本地模型(Ollama)接口
"""

from .llm_engine import LLMEngine, LLMMessage, LLMResponse
from .dashscope_llm import DashScopeLLM
from .openai_llm import OpenAILLM

__all__ = ['LLMEngine', 'LLMMessage', 'LLMResponse', 'DashScopeLLM', 'OpenAILLM']
