"""
音色库模块 —— 参考音频库与语义匹配

设计原则:
- 引擎无关: 音色语义标签与具体TTS引擎解耦
- LLM匹配: 利用大语言模型的语义理解能力进行音色匹配
- 向后兼容: 原有voice_id机制继续可用
- 预留扩展: S2 Pro接入时只需新增engine_params
"""

from .voice_library import VoiceLibrary, VoiceEntry
from .matcher import VoiceMatcher

__all__ = ["VoiceLibrary", "VoiceEntry", "VoiceMatcher"]
