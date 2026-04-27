"""
剧本解析器 —— Layer 1 → Layer 2

职责:
1. 解析用户输入的剧本（YAML/JSON/纯文本）
2. 调用LLM为每句台词生成TTS导演指令
3. 识别需要后期处理的效果点
4. 输出结构化项目（StructuredProject）

设计原则:
- LLM只负责"导演语言 → 结构化指令"的翻译
- 不直接生成音频，只生成元数据
- 可复现: 相同的输入应产生相同的输出（temperature=0）
"""

import json
import yaml
from typing import Optional
from ..models.schemas import (
    ScriptInput, Character, Scene, Line,
    StructuredProject, StructuredScene, TTSTask, PostEffect, EffectType
)
from ..llm.llm_engine import LLMEngine, LLMMessage
from ..llm.dashscope_llm import DashScopeLLM


class ScriptParser:
    """剧本解析器"""

    def __init__(self, llm_engine: Optional[LLMEngine] = None, api_key: Optional[str] = None, model: str = "qwen-turbo"):
        """
        Args:
            llm_engine: LLM引擎实例（优先使用）
            api_key: API Key（llm_engine为None时，自动创建DashScopeLLM）
            model: 模型名称（llm_engine为None时使用）
        """
        if llm_engine:
            self.llm = llm_engine
        elif api_key:
            self.llm = DashScopeLLM(api_key=api_key, model=model)
        else:
            raise ValueError("必须提供llm_engine或api_key")

    def parse_yaml(self, yaml_content: str) -> ScriptInput:
        """从YAML内容解析剧本输入"""
        data = yaml.safe_load(yaml_content)
        
        characters = {}
        for name, cfg in data.get("characters", {}).items():
            characters[name] = Character(
                name=name,
                voice_id=cfg.get("voice"),
                description=cfg.get("description", ""),
                default_emotion=cfg.get("default_emotion", "neutral")
            )
        
        scenes = []
        for sc in data.get("scenes", []):
            lines = []
            for ln in sc.get("lines", []):
                lines.append(Line(
                    character=ln.get("character", ""),
                    text=ln.get("text", ""),
                    stage_direction=ln.get("stage_direction", ""),
                    is_narration=ln.get("is_narration", False),
                    overlap_with_prev=ln.get("overlap_with_prev", False),
                    interrupt_prev=ln.get("interrupt_prev", False),
                    pause_after_sec=ln.get("pause_after_sec")
                ))
            scenes.append(Scene(
                scene_id=sc.get("scene_id", ""),
                setting=sc.get("setting", ""),
                atmosphere=sc.get("atmosphere", ""),
                lines=lines,
                bgm=sc.get("bgm"),
                sfx=sc.get("sfx", [])
            ))
        
        return ScriptInput(
            title=data.get("title", "未命名项目"),
            characters=characters,
            scenes=scenes,
            special_requirements=data.get("special_requirements", "")
        )

    def _build_system_prompt(self) -> str:
        """
        构建LLM系统提示词
        定义导演指令生成的规则
        """
        return """你是一位专业的AI配音导演。你的任务是将剧本解析为精确的TTS导演指令。

## 输入格式
剧本包含：角色设定、场景描述、台词、舞台指示

## 输出格式
对每一句台词，输出以下结构化信息：
- instruction: 发送给TTS引擎的导演指令（≤100字符，cosyvoice限制）
- speed_ratio: 语速倍率（0.6-1.5）
- effects: 后期效果列表（TTS无法实现的精确控制）

## 指令生成规则

1. **情绪基调**: 用精准的情绪词，避免模糊描述
   ✅ 好: "压抑的悲伤，尾音微颤"
   ❌ 差: "很伤心地读"

2. **语速控制**: 通过speed_ratio精确调节
   - 极度压抑: 0.6-0.7
   - 缓慢沉重: 0.8-0.9
   - 正常: 1.0
   - 急促紧张: 1.2-1.5

3. **后期效果标记**（TTS无法实现，需后期处理）:
   - SILENCE_INSERT: 精确停顿（如"停顿2秒"）
   - VOLUME_ENVELOPE: 音量变化（如"声音渐弱"）
   - BREATH_OVERLAY: 气息/哽咽（如"深吸一口气"）
   - TREMBLE: 尾音颤抖加强
   - FADE_OUT: 淡出

4. **约束**: 
   - 指令总长度≤100字符（中文算2字符）
   - 只描述TTS能理解的内容（情绪、语速、语气）
   - 精确控制（停顿时长、音量变化）放在effects中

## 输出JSON格式
{
  "scenes": [
    {
      "scene_id": "...",
      "tasks": [
        {
          "text": "台词文本",
          "character": "角色名",
          "instruction": "TTS导演指令",
          "speed_ratio": 1.0,
          "effects": [
            {"effect_type": "SILENCE_INSERT", "params": {"duration": 2.0}}
          ]
        }
      ]
    }
  ]
}"""

    def _build_user_prompt(self, script: ScriptInput) -> str:
        """构建用户提示词"""
        # 角色设定
        chars_desc = []
        for name, char in script.characters.items():
            chars_desc.append(
                f"角色「{name}」: {char.description}"
                f"（默认情绪: {char.default_emotion}）"
            )
        
        # 场景和台词
        scenes_desc = []
        for scene in script.scenes:
            lines_desc = []
            for i, line in enumerate(scene.lines):
                narration_mark = "[旁白]" if line.is_narration else ""
                overlap_mark = "[接话]" if line.overlap_with_prev else ""
                interrupt_mark = "[打断]" if line.interrupt_prev else ""
                pause_mark = f"[停顿{line.pause_after_sec}s]" if line.pause_after_sec else ""
                stage = f"（{line.stage_direction}）" if line.stage_direction else ""
                
                lines_desc.append(
                    f"  {i+1}. {line.character}{narration_mark}: "
                    f"{line.text} {stage} {overlap_mark}{interrupt_mark}{pause_mark}"
                )
            
            scenes_desc.append(
                f"场景「{scene.scene_id}」: {scene.setting}\n"
                f"氛围: {scene.atmosphere}\n"
                + "\n".join(lines_desc)
            )
        
        return f"""请为以下剧本生成精确的TTS导演指令和后期效果。

## 全局要求
{script.special_requirements}

## 角色设定
{chr(10).join(chars_desc)}

## 剧本内容
{chr(10).join(scenes_desc)}

请严格按照系统提示中的JSON格式输出。"""

    def parse(self, script: ScriptInput) -> StructuredProject:
        """
        调用LLM解析剧本，生成结构化指令
        """
        messages = [
            LLMMessage(role="system", content=self._build_system_prompt()),
            LLMMessage(role="user", content=self._build_user_prompt(script)),
        ]
        
        try:
            response = self.llm.chat(
                messages=messages,
                temperature=0.1,
                response_format={"type": "json_object"}
            )
            
            parsed = json.loads(response.content)
            
            # 转换为StructuredProject
            return self._convert_to_structured(script, parsed)
            
        except Exception as e:
            # LLM解析失败时，回退到简单规则解析
            print(f"LLM解析失败，使用回退模式: {e}")
            return self._fallback_parse(script)

    def _convert_to_structured(self, original: ScriptInput,
                                parsed: dict) -> StructuredProject:
        """将LLM输出转换为StructuredProject"""
        structured_scenes = []
        
        for scene_data in parsed.get("scenes", []):
            scene_id = scene_data.get("scene_id", "")
            
            # 找到原始场景
            orig_scene = None
            for s in original.scenes:
                if s.scene_id == scene_id:
                    orig_scene = s
                    break
            
            tasks = []
            for task_data in scene_data.get("tasks", []):
                # 解析effects
                effects = []
                for ef in task_data.get("effects", []):
                    try:
                        effect_type = EffectType(ef.get("effect_type", "SILENCE_INSERT"))
                        effects.append(PostEffect(
                            effect_type=effect_type,
                            params=ef.get("params", {})
                        ))
                    except ValueError:
                        pass  # 忽略不认识的effect类型
                
                # 获取角色的voice_id
                char_name = task_data.get("character", "")
                voice_id = None
                if char_name in original.characters:
                    voice_id = original.characters[char_name].voice_id
                
                tasks.append(TTSTask(
                    task_id=f"{scene_id}_{len(tasks)+1}",
                    text=task_data.get("text", ""),
                    character=char_name,
                    instruction=task_data.get("instruction", ""),
                    voice_id=voice_id,
                    speed_ratio=task_data.get("speed_ratio", 1.0),
                    effects=effects
                ))
            
            structured_scenes.append(StructuredScene(
                scene_id=scene_id,
                setting=orig_scene.setting if orig_scene else "",
                atmosphere=orig_scene.atmosphere if orig_scene else "",
                tasks=tasks,
                bgm=orig_scene.bgm if orig_scene else None,
                sfx=orig_scene.sfx if orig_scene else []
            ))
        
        return StructuredProject(
            title=original.title,
            characters=original.characters,
            scenes=structured_scenes,
            global_requirements=original.special_requirements
        )

    def _fallback_parse(self, script: ScriptInput) -> StructuredProject:
        """
        LLM失败时的回退解析
        基于规则生成简单的结构化指令
        """
        structured_scenes = []
        
        for scene in script.scenes:
            tasks = []
            for i, line in enumerate(scene.lines):
                # 简单规则：根据stage_direction生成指令
                instruction = line.stage_direction or "自然朗读"
                
                # 识别常见效果词
                effects = []
                sd = line.stage_direction
                if sd:
                    if "停顿" in sd or "暂停" in sd:
                        # 尝试提取数字
                        import re
                        nums = re.findall(r'(\d+(?:\.\d+)?)', sd)
                        duration = float(nums[0]) if nums else 1.0
                        effects.append(PostEffect(
                            EffectType.SILENCE_INSERT,
                            {"duration": duration, "position": "after"}
                        ))
                    if "哽咽" in sd or "气声" in sd or "呼吸" in sd:
                        effects.append(PostEffect(
                            EffectType.BREATH_OVERLAY,
                            {"intensity": "medium", "position": "before"}
                        ))
                    if "颤抖" in sd or "颤音" in sd:
                        effects.append(PostEffect(
                            EffectType.TREMBLE,
                            {"intensity": "medium"}
                        ))
                    if "渐弱" in sd or "变小" in sd:
                        effects.append(PostEffect(
                            EffectType.VOLUME_ENVELOPE,
                            {"curve": "fade_out", "amount": 0.3}
                        ))
                
                # 语速规则
                speed = 1.0
                if sd:
                    if "缓慢" in sd or "慢" in sd:
                        speed = 0.8
                    elif "快" in sd or "急促" in sd:
                        speed = 1.3
                    elif "压抑" in sd or "沉重" in sd:
                        speed = 0.7
                
                voice_id = script.characters.get(line.character, Character("")).voice_id
                
                tasks.append(TTSTask(
                    task_id=f"{scene.scene_id}_{i+1}",
                    text=line.text,
                    character=line.character,
                    instruction=instruction[:50],  # 截断确保不超限
                    voice_id=voice_id,
                    speed_ratio=speed,
                    effects=effects
                ))
            
            structured_scenes.append(StructuredScene(
                scene_id=scene.scene_id,
                setting=scene.setting,
                atmosphere=scene.atmosphere,
                tasks=tasks,
                bgm=scene.bgm,
                sfx=scene.sfx
            ))
        
        return StructuredProject(
            title=script.title,
            characters=script.characters,
            scenes=structured_scenes,
            global_requirements=script.special_requirements
        )
