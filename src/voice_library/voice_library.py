"""
音色库核心类

管理音色条目集合，提供查询、筛选、引擎参数提取能力。
"""

import yaml
import json
from pathlib import Path
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any, Literal


@dataclass
class VoiceEntry:
    """单条音色条目 —— 引擎无关的语义描述 + 引擎特定的执行参数"""
    id: str
    name: str
    gender: Literal["male", "female", "neutral"]
    age_group: Literal["child", "teen", "young_adult", "middle", "elderly"]
    personality: List[str] = field(default_factory=list)
    voice_quality: List[str] = field(default_factory=list)
    description: str = ""
    source: str = "cosyvoice_preset"  # cosyvoice_preset / uploaded / generated
    engine_params: Dict[str, Any] = field(default_factory=dict)
    preview_audio_path: Optional[str] = None
    embedding: Optional[List[float]] = None  # 预留: 音色嵌入向量

    def get_engine_param(self, engine_type: str, key: str, default=None):
        """获取指定引擎的参数"""
        params = self.engine_params.get(engine_type, {})
        return params.get(key, default)

    def to_dict(self) -> dict:
        """序列化为字典"""
        return {
            "id": self.id,
            "name": self.name,
            "gender": self.gender,
            "age_group": self.age_group,
            "personality": self.personality,
            "voice_quality": self.voice_quality,
            "description": self.description,
            "source": self.source,
            "engine_params": self.engine_params,
            "preview_audio_path": self.preview_audio_path,
        }

    def to_summary(self) -> str:
        """生成用于LLM匹配的简要描述"""
        parts = [
            f"ID: {self.id} | 名称: {self.name}",
            f"性别: {self._gender_cn()}",
            f"年龄段: {self._age_cn()}",
        ]
        if self.personality:
            parts.append(f"性格: {', '.join(self.personality)}")
        if self.voice_quality:
            parts.append(f"声线: {', '.join(self.voice_quality)}")
        parts.append(f"描述: {self.description}")
        return "；".join(parts)

    def _gender_cn(self) -> str:
        return {"male": "男", "female": "女", "neutral": "中性"}.get(self.gender, self.gender)

    def _age_cn(self) -> str:
        return {
            "child": "儿童", "teen": "少年",
            "young_adult": "青年", "middle": "中年", "elderly": "老年"
        }.get(self.age_group, self.age_group)


class VoiceLibrary:
    """音色库 —— 管理所有可用音色条目"""

    def __init__(self, presets_path: Optional[str] = None):
        """
        Args:
            presets_path: 预设音色YAML文件路径，None则使用内置预设
        """
        self.voices: Dict[str, VoiceEntry] = {}
        self._load_presets(presets_path)

    def _load_presets(self, path: Optional[str] = None):
        """从YAML加载预设音色"""
        if path is None:
            path = Path(__file__).parent / "voice_presets.yaml"
        else:
            path = Path(path)

        if not path.exists():
            return

        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)

        for v in data.get("voices", []):
            entry = VoiceEntry(
                id=v["id"],
                name=v["name"],
                gender=v["gender"],
                age_group=v["age_group"],
                personality=v.get("personality", []),
                voice_quality=v.get("voice_quality", []),
                description=v.get("description", ""),
                source=v.get("source", "cosyvoice_preset"),
                engine_params=v.get("engine_params", {}),
                preview_audio_path=v.get("preview_audio_path"),
            )
            self.voices[entry.id] = entry

    def get(self, voice_id: str) -> Optional[VoiceEntry]:
        """根据ID获取音色条目"""
        return self.voices.get(voice_id)

    def list_all(self) -> List[VoiceEntry]:
        """列出所有音色"""
        return list(self.voices.values())

    def filter_by(self,
                  gender: Optional[str] = None,
                  age_group: Optional[str] = None,
                  personality_tag: Optional[str] = None,
                  voice_quality_tag: Optional[str] = None) -> List[VoiceEntry]:
        """按标签筛选音色"""
        results = []
        for v in self.voices.values():
            if gender and v.gender != gender:
                continue
            if age_group and v.age_group != age_group:
                continue
            if personality_tag and personality_tag not in v.personality:
                continue
            if voice_quality_tag and voice_quality_tag not in v.voice_quality:
                continue
            results.append(v)
        return results

    def get_candidates(self, character_desc: str, top_k: int = 10) -> List[VoiceEntry]:
        """
        根据角色描述获取候选音色（简单关键词匹配，供LLM进一步筛选）
        
        策略:
        1. 从描述中提取性别关键词，先按性别筛选
        2. 从描述中提取年龄关键词，再按年龄筛选
        3. 返回top_k个候选
        """
        desc = character_desc.lower()

        # 性别推断
        gender = None
        if any(k in desc for k in ["男", "他", "父亲", "爷爷", "少年", "男孩"]):
            gender = "male"
        elif any(k in desc for k in ["女", "她", "母亲", "奶奶", "少女", "女孩"]):
            gender = "female"

        # 年龄推断
        age_group = None
        if any(k in desc for k in ["童", "孩", "岁", "小"]):
            # 判断是儿童还是少年
            if any(k in desc for k in ["10", "8", "7", "6", "童"]):
                age_group = "child"
            else:
                age_group = "teen"
        elif any(k in desc for k in ["老", "60", "70", "80", "沧桑", "岁月"]):
            age_group = "elderly"
        elif any(k in desc for k in ["中", "40", "45", "50", "大叔", "阿姨"]):
            age_group = "middle"
        elif any(k in desc for k in ["25", "26", "27", "28", "29", "30", "青年", "年轻"]):
            age_group = "young_adult"

        # 先按性别筛选
        candidates = self.filter_by(gender=gender)

        # 再按年龄筛选（如果有）
        if age_group:
            age_filtered = [v for v in candidates if v.age_group == age_group]
            if age_filtered:
                candidates = age_filtered

        # 如果筛选后太少，放宽年龄条件
        if len(candidates) < 3 and gender:
            candidates = self.filter_by(gender=gender)

        return candidates[:top_k]

    def add_voice(self, entry: VoiceEntry):
        """添加自定义音色"""
        self.voices[entry.id] = entry

    def remove_voice(self, voice_id: str) -> bool:
        """移除音色"""
        if voice_id in self.voices:
            del self.voices[voice_id]
            return True
        return False

    def get_voice_id_for_engine(self, voice_id: str, engine_type: str = "cosyvoice") -> Optional[str]:
        """
        获取指定引擎可用的音色标识
        
        例如: CosyVoice使用voice_id，S2 Pro使用reference_audio路径
        """
        entry = self.get(voice_id)
        if not entry:
            return None

        if engine_type == "cosyvoice":
            return entry.get_engine_param("cosyvoice", "voice_id")
        elif engine_type == "s2pro":
            # S2 Pro使用参考音频路径
            ref = entry.get_engine_param("s2pro", "reference_audio")
            if ref:
                return ref
            # 如果没有专用参考音频，使用预览音频作为fallback
            return entry.preview_audio_path
        elif engine_type == "qwen3":
            # Qwen3不支持自定义音色
            return None
        return None

    def to_dict_list(self) -> List[dict]:
        """导出为字典列表"""
        return [v.to_dict() for v in self.voices.values()]
