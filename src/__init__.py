"""
AI配音导演协议 (Dubbing Director Protocol, DDP)

让AI广播剧和AI播客的制作像写剧本一样简单。

核心流程:
1. 写剧本（YAML）
2. AI导演自动解析并生成每句的导演指令
3. TTS引擎合成 + 后期处理
4. 输出多轨音频 + 时间轴标记

Usage:
    from ai_dubbing_director import DirectorEngine
    
    engine = DirectorEngine(api_key="your_key")
    output = engine.produce("script.yaml")
"""

from .director_engine import DirectorEngine
from .models.schemas import ScriptInput, Character, Scene, Line

__version__ = "0.1.0"
__all__ = ["DirectorEngine", "ScriptInput", "Character", "Scene", "Line"]
