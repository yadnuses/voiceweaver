"""
配音导演协议 (Dubbing Director Protocol, DDP)
核心数据模型 —— 所有模块的契约层

设计原则:
1. 引擎无关: TTS引擎通过统一接口接入，可随时替换
2. 声明式后期: 效果通过声明式规则定义，由处理器执行
3. 时序精确: 每句台词有精确的时间轴定位
4. 多轨分离: 每个角色/音轨独立，方便精修
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any, Literal
from enum import Enum


# ───────────────────────────────────────────────
# Layer 1: 用户输入层
# ───────────────────────────────────────────────

@dataclass
class Character:
    """角色定义"""
    name: str                          # 角色名（如"林晓"）
    voice_id: Optional[str] = None     # 音色库条目ID（空则使用引擎默认或自动匹配）
    description: str = ""              # 声音画像描述（供LLM生成prompt和音色匹配用）
    default_emotion: str = "neutral"   # 默认情绪基调
    voice_matched_by: str = ""         # 音色匹配方式: "auto"(LLM自动) / "manual"(用户手动) / "preset"(剧本预设)


@dataclass
class Line:
    """单句台词"""
    character: str                     # 说话角色名
    text: str                          # 台词文本
    stage_direction: str = ""          # 舞台指示/导演备注（如"强忍泪水"）
    is_narration: bool = False         # 是否为旁白
    overlap_with_prev: bool = False    # 是否与上一句重叠
    interrupt_prev: bool = False       # 是否打断上一句
    pause_after_sec: Optional[float] = None  # 说完后的停顿（秒）


@dataclass
class Scene:
    """场景"""
    scene_id: str
    setting: str = ""                  # 场景描述（如"雨夜站台"）
    atmosphere: str = ""               # 氛围基调
    lines: List[Line] = field(default_factory=list)
    bgm: Optional[str] = None          # 背景音乐/环境音
    sfx: List[str] = field(default_factory=list)  # 音效列表


@dataclass
class ScriptInput:
    """用户输入的完整剧本"""
    title: str
    characters: Dict[str, Character] = field(default_factory=dict)
    scenes: List[Scene] = field(default_factory=list)
    special_requirements: str = ""     # 全局特殊要求


# ───────────────────────────────────────────────
# Layer 2: 结构化指令层（LLM解析输出）
# ───────────────────────────────────────────────

class EffectType(Enum):
    """后期效果类型"""
    SILENCE_INSERT = "silence_insert"      # 插入静音
    VOLUME_ENVELOPE = "volume_envelope"    # 音量包络
    BREATH_OVERLAY = "breath_overlay"      # 气息叠加
    TREMBLE = "tremble"                    # 颤音效果
    FADE_IN = "fade_in"                    # 淡入
    FADE_OUT = "fade_out"                  # 淡出
    REVERB = "reverb"                      # 混响
    EQ_ADJUST = "eq_adjust"                # EQ调整


@dataclass
class PostEffect:
    """后期处理效果"""
    effect_type: EffectType
    params: Dict[str, Any] = field(default_factory=dict)
    # 通用参数说明:
    # - duration: 持续时间（秒）
    # - intensity: 强度 (light/medium/heavy)
    # - position: 应用位置 (before/after/whole)
    # - curve: 曲线类型 (linear/exponential/s-curve)


@dataclass
class TTSTask:
    """单句TTS任务"""
    task_id: str
    text: str
    character: str
    instruction: str                   # 发送给TTS引擎的导演指令
    voice_id: Optional[str] = None     # 音色ID
    speed_ratio: float = 1.0           # 语速倍率（0.5-2.0）
    pitch_shift: float = 0.0           # 音调偏移（半音）
    effects: List[PostEffect] = field(default_factory=list)
    estimated_duration: float = 0.0    # 预估时长（秒，用于时序规划）


@dataclass
class StructuredScene:
    """结构化场景"""
    scene_id: str
    setting: str
    atmosphere: str
    tasks: List[TTSTask] = field(default_factory=list)
    bgm: Optional[str] = None
    sfx: List[str] = field(default_factory=list)


@dataclass
class StructuredProject:
    """LLM解析后的完整结构化项目"""
    title: str
    characters: Dict[str, Character]
    scenes: List[StructuredScene]
    global_requirements: str


# ───────────────────────────────────────────────
# Layer 3-4: 时间轴与输出层
# ───────────────────────────────────────────────

@dataclass
class AudioClip:
    """音频片段（时间轴上的原子单元）"""
    clip_id: str
    track_id: str                      # 所属音轨
    source_file: Optional[str] = None  # 原始音频文件路径（TTS生成或音效）
    start_time: float = 0.0            # 在时间轴上的起始位置（秒）
    duration: float = 0.0              # 时长（秒）
    text: str = ""                     # 对应文本
    character: Optional[str] = None    # 说话角色
    effects_applied: List[PostEffect] = field(default_factory=list)
    is_processed: bool = False         # 是否已完成后期处理


@dataclass
class Track:
    """音轨"""
    track_id: str
    track_type: Literal["dialog", "narration", "sfx", "bgm", "master"]
    character: Optional[str] = None    # 对话轨关联的角色
    clips: List[AudioClip] = field(default_factory=list)
    is_solo: bool = False              # 是否独奏（导出时可选）
    is_mute: bool = False


@dataclass
class TimelineMarker:
    """时间轴标记"""
    time: float                        # 时间点（秒）
    label: str                         # 标记文本
    color: str = "#FFD700"             # 标记颜色
    category: Literal["scene", "line", "effect", "note"] = "note"


@dataclass
class Timeline:
    """完整时间轴"""
    total_duration: float = 0.0
    tracks: List[Track] = field(default_factory=list)
    markers: List[TimelineMarker] = field(default_factory=list)
    sample_rate: int = 24000
    bit_depth: int = 16


@dataclass
class ProjectOutput:
    """最终输出产物"""
    project_title: str
    timeline: Timeline
    # 多轨音频文件路径（每个音轨一个文件）
    track_files: Dict[str, str] = field(default_factory=dict)
    # 混音后的总输出
    mixed_file: Optional[str] = None
    # 时间轴标记文件
    marker_file: Optional[str] = None
    # 项目元数据JSON
    metadata_file: Optional[str] = None
    # 执行日志
    logs: List[str] = field(default_factory=list)
