"""
TTS引擎抽象层 —— 所有TTS实现的统一接口

设计原则:
- 引擎无关: 新增引擎只需实现此基类
- 异步友好: 支持批量并行生成
- 容错处理: 单句失败不影响整体
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Optional, BinaryIO, Dict, Any
import io


@dataclass
class TTSResult:
    """TTS生成结果"""
    task_id: str
    audio_data: Optional[bytes] = None     # 音频二进制数据
    sample_rate: int = 24000
    format: str = "wav"                    # wav / mp3 / pcm
    duration_sec: float = 0.0
    success: bool = False
    error_msg: Optional[str] = None
    engine_name: str = ""                  # 实际使用的引擎


@dataclass
class VoiceProfile:
    """
    音色档案 —— 引擎无关的音色描述 + 引擎特定的执行参数
    
    设计意图:
    - 上层（角色、剧本）只关心"用哪个音色"（voice_id）
    - 下层（TTS引擎）根据voice_id和引擎类型获取具体参数
    - S2 Pro接入时，只需在engine_params中增加s2pro的reference_audio路径
    """
    voice_id: str = ""                     # 音色库条目ID
    engine_type: str = "cosyvoice"         # cosyvoice / s2pro / qwen3
    engine_params: Dict[str, Any] = field(default_factory=dict)
    # 例如 cosyvoice: {"voice_id": "longyichen"}
    # 例如 s2pro: {"reference_audio": "/path/to/ref.wav"}


class TTSEngine(ABC):
    """TTS引擎抽象基类"""

    def __init__(self, api_key: str, base_url: Optional[str] = None):
        self.api_key = api_key
        self.base_url = base_url
        self.name = "abstract"

    @abstractmethod
    def synthesize(self, text: str, instruction: str,
                   voice_id: Optional[str] = None,
                   speed: float = 1.0) -> TTSResult:
        """
        单句合成
        
        Args:
            text: 要合成的文本
            instruction: 导演指令（如"悲伤的语气，语速缓慢"）
            voice_id: 音色ID（None则使用引擎默认）
            speed: 语速倍率
        
        Returns:
            TTSResult: 包含音频数据和元信息
        """
        pass

    @abstractmethod
    def synthesize_batch(self, texts: List[str], instructions: List[str],
                         voice_id: Optional[str] = None,
                         speed: float = 1.0) -> List[TTSResult]:
        """批量合成（默认串行，引擎支持时可并行优化）"""
        pass

    @abstractmethod
    def is_available(self) -> bool:
        """检查引擎是否可用（API连通性测试）"""
        pass

    def estimate_duration(self, text: str, speed: float = 1.0) -> float:
        """
        预估音频时长（秒）
        中文约每秒3-4个字，考虑标点和停顿
        """
        import re
        # 去除空白
        clean = text.strip()
        # 中文字符数
        chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', clean))
        # 其他字符（英文、数字）按0.5个中文字符算
        other_chars = len(re.findall(r'[a-zA-Z0-9]', clean))
        # 标点符号增加停顿
        punctuations = len(re.findall(r'[，。！？；：、""''（）]', clean))
        
        total_units = chinese_chars + other_chars * 0.5 + punctuations * 0.3
        base_duration = total_units / 3.5  # 中速约每秒3.5个字
        return base_duration / speed
