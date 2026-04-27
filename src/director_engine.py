"""
导演引擎 —— 核心调度器

职责:
- 协调Parser → TTS Engine → Post Processor → Orchestrator → Exporter
- 提供高层次的produce()接口
- 管理引擎选择和容错

使用流程:
1. 加载剧本（YAML）
2. LLM解析为结构化指令
3. TTS引擎合成（每句独立）
4. 后期处理（效果叠加）
5. 时序编排（多轨对齐）
6. 导出多轨音频 + 标记文件
"""

import os
import yaml
from typing import Optional, Dict
from pathlib import Path
from dotenv import load_dotenv

from .models.schemas import ScriptInput, StructuredProject, Timeline, ProjectOutput
from .parser.script_parser import ScriptParser
from .engine.tts_engine import TTSEngine
from .engine.cosyvoice_driver import CosyVoiceDriver
from .engine.qwen3tts_driver import Qwen3TTSDriver
from .engine.sambert_driver import SambertDriver
from .engine.post_processor import PostProcessor
from .voice_library import VoiceLibrary, VoiceMatcher
from .orchestrator.timeline import TimelineOrchestrator
from .exporter.multi_track import MultiTrackExporter
from .llm.llm_engine import LLMEngine
from .llm.openai_llm import OpenAILLM

# 加载环境变量
load_dotenv()


class DirectorEngine:
    """AI配音导演引擎"""

    def __init__(self,
                 api_key: Optional[str] = None,
                 tts_engine: Optional[TTSEngine] = None,
                 output_dir: str = "./output",
                 llm_model: Optional[str] = None,
                 llm_engine: Optional[LLMEngine] = None):
        """
        初始化导演引擎
        
        Args:
            api_key: 百炼DashScope API Key（用于TTS，默认从环境变量读取）
            tts_engine: TTS引擎实例（None则自动选择可用引擎）
            output_dir: 输出目录
            llm_model: LLM模型名称（默认从环境变量读取）
            llm_engine: 自定义LLM引擎实例（None则自动创建DeepSeek）
        """
        # 从环境变量读取配置
        self.api_key = api_key or os.environ.get("DASHSCOPE_API_KEY", "")
        
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # 初始化LLM引擎（默认DeepSeek）
        if llm_engine:
            self.parser = ScriptParser(llm_engine=llm_engine)
        else:
            # 优先使用DeepSeek
            deepseek_key = os.environ.get("DEEPSEEK_API_KEY")
            deepseek_model = llm_model or os.environ.get("DEEPSEEK_MODEL", "deepseek-chat")
            deepseek_base = os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1")
            
            if deepseek_key:
                ds_llm = OpenAILLM(
                    api_key=deepseek_key,
                    model=deepseek_model,
                    base_url=deepseek_base
                )
                self.parser = ScriptParser(llm_engine=ds_llm)
                print(f"🧠 使用DeepSeek进行剧本解析: {deepseek_model}")
            else:
                # 回退到DashScope
                self.parser = ScriptParser(api_key=self.api_key, model=llm_model or "qwen-turbo")
                print("🧠 使用DashScope进行剧本解析")
        
        self.post_processor = PostProcessor()
        self.orchestrator = TimelineOrchestrator()
        self.exporter = MultiTrackExporter(output_dir)
        
        # 音色库与匹配器
        self.voice_library = VoiceLibrary()
        self.voice_matcher = VoiceMatcher(self.parser.llm, self.voice_library)
        
        # TTS引擎
        self.tts_engine = tts_engine
        self._auto_select_engine = tts_engine is None
        self._default_engine_type = "sambert"  # 默认使用sambert（可用性最好）

    def _get_engine(self, voice_id: Optional[str] = None) -> TTSEngine:
        """获取可用的TTS引擎"""
        if self.tts_engine and not self._auto_select_engine:
            return self.tts_engine
        
        # 自动选择引擎策略
        # 1. 优先sambert（当前最稳定可用，支持12款预设音色）
        engine = SambertDriver(self.api_key)
        if engine.is_available():
            return engine
        
        # 2. 回退qwen3-tts（可用但无音色控制）
        engine = Qwen3TTSDriver(self.api_key)
        if engine.is_available():
            return engine
        
        # 3. 最后尝试cosyvoice（需要自定义音色）
        if voice_id:
            engine = CosyVoiceDriver(self.api_key, voice_id)
            if engine.is_available():
                return engine
        
        raise RuntimeError("没有可用的TTS引擎，请检查API Key和网络连接")

    def produce(self, script_path: str,
                voice_id: Optional[str] = None,
                mix_down: bool = False) -> ProjectOutput:
        """
        主生产流程
        
        Args:
            script_path: 剧本文件路径（YAML）
            voice_id: 自定义音色ID（cosyvoice需要）
            mix_down: 是否生成混音总输出
        
        Returns:
            ProjectOutput: 包含所有输出文件路径
        """
        print(f"🎬 开始制作: {script_path}")
        
        # 1. 加载剧本
        print("📖 加载剧本...")
        with open(script_path, 'r', encoding='utf-8') as f:
            script = self.parser.parse_yaml(f.read())
        print(f"   项目: {script.title}")
        print(f"   角色: {', '.join(script.characters.keys())}")
        print(f"   场景: {len(script.scenes)}")
        
        # 1.5 自动匹配音色（未指定voice_id的角色）
        characters_to_match = {}
        for name, char in script.characters.items():
            if not char.voice_id and char.description:
                characters_to_match[name] = char.description
        
        if characters_to_match:
            print("🎭 AI导演为角色匹配音色...")
            matched = self.voice_matcher.match_for_characters(characters_to_match)
            for name, match_info in matched.items():
                if match_info["voice_id"]:
                    script.characters[name].voice_id = match_info["voice_id"]
                    script.characters[name].voice_matched_by = "auto"
                    print(f"   [{name}] -> {match_info['voice_name']} ({match_info['score']}分)")
        
        # 2. LLM解析为结构化指令
        print("🧠 AI导演解析剧本...")
        project = self.parser.parse(script)
        total_lines = sum(len(s.tasks) for s in project.scenes)
        print(f"   生成 {total_lines} 句导演指令")
        
        # 3. TTS合成
        print("🔊 TTS合成中...")
        engine = self._get_engine(voice_id)
        print(f"   使用引擎: {engine.name}")
        
        audio_data_map: Dict[str, bytes] = {}  # clip_id -> audio_bytes
        actual_durations: Dict[str, float] = {}  # task_id -> duration
        
        for scene in project.scenes:
            for task in scene.tasks:
                # 获取角色音色
                char_voice = task.voice_id
                if not char_voice and task.character in project.characters:
                    char_voice = project.characters[task.character].voice_id
                
                print(f"   [{task.character}] {task.text[:20]}...", end=" ")
                
                result = engine.synthesize(
                    text=task.text,
                    instruction=task.instruction,
                    voice_id=char_voice,
                    speed=task.speed_ratio
                )
                
                if result.success and result.audio_data:
                    # 4. 后期处理
                    processed = self.post_processor.process(
                        audio_data=result.audio_data,
                        effects=task.effects,
                        input_format=result.format
                    )
                    
                    audio_data_map[task.task_id] = processed
                    actual_durations[task.task_id] = result.duration_sec
                    print(f"✅ ({result.duration_sec:.1f}s)")
                else:
                    print(f"❌ {result.error_msg}")
                    # 使用预估时长占位
                    actual_durations[task.task_id] = engine.estimate_duration(
                        task.text, task.speed_ratio
                    )
        
        # 5. 时序编排
        print("⏱️ 编排时间轴...")
        timeline = self.orchestrator.build_timeline(project, actual_durations)
        print(f"   总时长: {timeline.total_duration:.1f}s")
        print(f"   音轨: {len(timeline.tracks)}")
        
        # 6. 导出
        print("💾 导出文件...")
        output = self.exporter.export(
            timeline=timeline,
            audio_data_map=audio_data_map,
            project_title=script.title,
            mix_down=mix_down
        )
        
        print("\n✅ 制作完成!")
        print(f"   输出目录: {self.output_dir}")
        print(f"   音轨文件:")
        for track_id, path in output.track_files.items():
            print(f"     {track_id}: {path}")
        print(f"   标记文件: {output.marker_file}")
        if output.mixed_file:
            print(f"   混音输出: {output.mixed_file}")
        
        return output

    def preview(self, script_path: str,
                scene_index: int = 0,
                voice_id: Optional[str] = None) -> str:
        """
        快速预览模式
        只合成指定场景，生成单轨混音，用于快速验证导演指令
        
        Args:
            script_path: 剧本文件路径
            scene_index: 场景索引（默认第一个场景）
            voice_id: 自定义音色ID
        
        Returns:
            混音文件路径
        """
        print(f"👁️ 快速预览: 场景 {scene_index}")
        
        # 加载并解析
        with open(script_path, 'r', encoding='utf-8') as f:
            script = self.parser.parse_yaml(f.read())
        
        project = self.parser.parse(script)
        
        if scene_index >= len(project.scenes):
            raise ValueError(f"场景索引 {scene_index} 超出范围 (共 {len(project.scenes)} 个)")
        
        scene = project.scenes[scene_index]
        engine = self._get_engine(voice_id)
        
        # 只合成该场景
        audio_segments = []
        for task in scene.tasks:
            char_voice = task.voice_id
            if not char_voice and task.character in project.characters:
                char_voice = project.characters[task.character].voice_id
            
            result = engine.synthesize(
                text=task.text,
                instruction=task.instruction,
                voice_id=char_voice,
                speed=task.speed_ratio
            )
            
            if result.success and result.audio_data:
                processed = self.post_processor.process(
                    audio_data=result.audio_data,
                    effects=task.effects,
                    input_format=result.format
                )
                audio_segments.append(processed)
        
        # 拼接为预览文件
        preview_data = self.post_processor.merge_audio(audio_segments, gap_ms=300)
        preview_path = self.output_dir / f"preview_scene{scene_index}.wav"
        with open(preview_path, 'wb') as f:
            f.write(preview_data)
        
        print(f"   预览文件: {preview_path}")
        return str(preview_path)

    def quick_synthesize(self, text: str, instruction: str,
                         voice_id: Optional[str] = None,
                         output_file: Optional[str] = None) -> str:
        """
        快速单句合成（绕过完整流程，直接合成）
        用于测试导演指令效果
        """
        engine = self._get_engine(voice_id)
        result = engine.synthesize(text, instruction, voice_id)
        
        if not result.success:
            raise RuntimeError(f"合成失败: {result.error_msg}")
        
        out_path = output_file or str(self.output_dir / "quick_test.wav")
        with open(out_path, 'wb') as f:
            f.write(result.audio_data)
        
        return out_path
