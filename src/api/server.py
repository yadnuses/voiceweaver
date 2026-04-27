"""
FastAPI后端服务

提供RESTful API供前端调用，实现完整的配音导演工作流。
"""

import os
import time
import json
import tempfile
from typing import List, Optional, Dict
from pathlib import Path
from dotenv import load_dotenv

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel

# 加载环境变量
load_dotenv()

# 导入核心模块（使用绝对导入，需要PYTHONPATH包含项目根目录）
from src.llm.llm_engine import LLMMessage
from src.llm.openai_llm import OpenAILLM
from src.engine.tts_engine import TTSEngine, TTSResult
from src.engine.qwen3tts_driver import Qwen3TTSDriver
from src.engine.sambert_driver import SambertDriver
from src.engine.post_processor import PostProcessor
from src.models.schemas import PostEffect, EffectType
from src.voice_library import VoiceLibrary, VoiceMatcher

app = FastAPI(title="AI配音导演API", version="0.1.0")

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ───────────────────────────────────────────────
# 内存数据存储
# ───────────────────────────────────────────────

class CharacterData(BaseModel):
    id: str
    name: str
    voiceId: str
    description: str
    color: str

class LineData(BaseModel):
    id: str
    characterId: str
    text: str
    stageDirection: str = ""
    isNarration: bool = False
    overlapWithPrev: bool = False
    interruptPrev: bool = False
    pauseAfterSec: Optional[float] = None
    instruction: Optional[str] = None
    speedRatio: float = 1.0
    effects: List[Dict] = []
    status: str = "pending"
    duration: Optional[float] = None

class SceneData(BaseModel):
    id: str
    setting: str
    atmosphere: str
    lines: List[LineData]

class ProjectData(BaseModel):
    id: str
    title: str
    specialRequirements: str = ""
    characters: List[CharacterData]
    scenes: List[SceneData]

# 当前项目（内存存储）
current_project: Optional[ProjectData] = None

# 音频文件缓存 {task_id: file_path}
audio_cache: Dict[str, str] = {}

# 音色库（全局单例）
voice_library = VoiceLibrary()
voice_matcher_instance = None

def get_voice_matcher():
    """获取音色匹配器（延迟初始化）"""
    global voice_matcher_instance
    if voice_matcher_instance is None:
        voice_matcher_instance = VoiceMatcher(get_llm(), voice_library)
    return voice_matcher_instance

# 初始化LLM引擎
def get_llm():
    api_key = os.environ.get("DEEPSEEK_API_KEY")
    if api_key:
        return OpenAILLM(api_key=api_key, model="deepseek-chat", base_url="https://api.deepseek.com/v1")
    raise HTTPException(500, "DEEPSEEK_API_KEY not configured")

# 初始化TTS引擎
def get_tts_engine():
    api_key = os.environ.get("DASHSCOPE_API_KEY")
    if not api_key:
        raise HTTPException(500, "DASHSCOPE_API_KEY not configured")
    # 优先使用sambert（可用性最好，支持12款预设音色）
    engine = SambertDriver(api_key=api_key)
    if engine.is_available():
        return engine
    # 回退qwen3-tts
    return Qwen3TTSDriver(api_key=api_key)

# ───────────────────────────────────────────────
# 音色库API
# ───────────────────────────────────────────────

@app.get("/api/voices")
def list_voices():
    """列出所有可用音色"""
    voices = voice_library.to_dict_list()
    return {
        "success": True,
        "voices": voices,
        "count": len(voices),
        "engine_type": "sambert"  # 当前使用的引擎
    }

@app.post("/api/voices/match")
def match_voice(data: Dict):
    """根据角色描述匹配最佳音色"""
    description = data.get("description", "")
    top_k = data.get("top_k", 3)
    
    if not description:
        raise HTTPException(400, "角色描述不能为空")
    
    try:
        matcher = get_voice_matcher()
        results = matcher.match(description, top_k=top_k)
        
        return {
            "success": True,
            "matches": [
                {
                    "voice_id": entry.id,
                    "voice_name": entry.name,
                    "gender": entry.gender,
                    "age_group": entry.age_group,
                    "personality": entry.personality,
                    "voice_quality": entry.voice_quality,
                    "description": entry.description,
                    "reason": reason,
                    "score": score,
                    "engine_params": entry.engine_params,
                }
                for entry, reason, score in results
            ]
        }
    except Exception as e:
        raise HTTPException(500, f"音色匹配失败: {str(e)}")

@app.get("/api/voices/{voice_id}/preview")
def preview_voice(voice_id: str):
    """生成并返回音色预览音频"""
    entry = voice_library.get(voice_id)
    if not entry:
        raise HTTPException(404, "音色不存在")
    
    try:
        engine = get_tts_engine()
        result = engine.synthesize(
            text=f"你好，我是{entry.name}。",
            instruction="",
            voice_id=voice_id
        )
        
        if not result.success or not result.audio_data:
            raise HTTPException(500, f"预览生成失败: {result.error_msg}")
        
        # 保存到临时文件
        suffix = ".wav" if result.format == "wav" else ".mp3"
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as f:
            f.write(result.audio_data)
            audio_path = f.name
        
        task_id = f"preview_{voice_id}_{int(time.time())}"
        audio_cache[task_id] = audio_path
        
        media_type = "audio/wav" if suffix == ".wav" else "audio/mpeg"
        return FileResponse(audio_path, media_type=media_type)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"预览生成失败: {str(e)}")

# ───────────────────────────────────────────────
# 项目API
# ───────────────────────────────────────────────

@app.get("/api/project")
def get_project():
    """获取当前项目"""
    if current_project is None:
        return {"project": None}
    return {"project": current_project.model_dump()}

@app.post("/api/project")
def create_project(data: Dict):
    """创建新项目"""
    global current_project
    current_project = ProjectData(
        id="project-1",
        title=data.get("title", "未命名项目"),
        specialRequirements=data.get("specialRequirements", ""),
        characters=[],
        scenes=[]
    )
    return {"project": current_project.model_dump()}

@app.post("/api/project/character")
def add_character(data: Dict):
    """添加角色"""
    global current_project
    if current_project is None:
        raise HTTPException(400, "No project created")
    
    char = CharacterData(
        id=f"char-{len(current_project.characters)+1}",
        name=data["name"],
        voiceId=data.get("voiceId", "alloy"),
        description=data.get("description", ""),
        color=data.get("color", "#7170ff")
    )
    current_project.characters.append(char)
    return {"character": char.model_dump()}

@app.post("/api/project/scene")
def add_scene(data: Dict):
    """添加场景"""
    global current_project
    if current_project is None:
        raise HTTPException(400, "No project created")
    
    scene = SceneData(
        id=f"scene-{len(current_project.scenes)+1}",
        setting=data.get("setting", "新场景"),
        atmosphere=data.get("atmosphere", ""),
        lines=[]
    )
    current_project.scenes.append(scene)
    return {"scene": scene.model_dump()}

@app.post("/api/project/line")
def add_line(data: Dict):
    """添加台词"""
    global current_project
    if current_project is None:
        raise HTTPException(400, "No project created")
    
    scene_id = data.get("sceneId")
    scene = next((s for s in current_project.scenes if s.id == scene_id), None)
    if not scene:
        raise HTTPException(404, "Scene not found")
    
    line = LineData(
        id=f"line-{len(scene.lines)+1}",
        characterId=data["characterId"],
        text=data["text"],
        stageDirection=data.get("stageDirection", ""),
        isNarration=data.get("isNarration", False),
        pauseAfterSec=data.get("pauseAfterSec")
    )
    scene.lines.append(line)
    return {"line": line.model_dump()}

# ───────────────────────────────────────────────
# AI解析API
# ───────────────────────────────────────────────

def _build_script_desc(project: ProjectData, scene_id: Optional[str] = None) -> str:
    """构建剧本描述文本"""
    script_desc = f"项目: {project.title}\n"
    script_desc += f"特殊要求: {project.specialRequirements}\n\n"
    script_desc += "角色:\n"
    for c in project.characters:
        script_desc += f"- {c.name}: {c.description}\n"
    
    script_desc += "\n场景:\n"
    target_scenes = [s for s in project.scenes if s.id == scene_id] if scene_id else project.scenes
    for s in target_scenes:
        script_desc += f"\n场景: {s.setting} ({s.atmosphere})\n"
        for line in s.lines:
            char = next((c for c in project.characters if c.id == line.characterId), None)
            char_name = char.name if char else "未知"
            script_desc += f"  {char_name}: \"{line.text}\" ({line.stageDirection})\n"
    return script_desc

@app.post("/api/ai/parse")
def ai_parse_script(data: Dict = {}):
    """
    AI读取剧本 + 编写分词
    
    Args:
        scene_id: 可选，指定只解析某个场景。为空则解析全部。
    """
    global current_project
    if current_project is None or not current_project.scenes:
        raise HTTPException(400, "No script to parse")
    
    scene_id = data.get("scene_id")
    target_scenes = [s for s in current_project.scenes if s.id == scene_id] if scene_id else current_project.scenes
    
    if not target_scenes:
        raise HTTPException(404, "Scene not found")
    
    try:
        llm = get_llm()
        script_desc = _build_script_desc(current_project, scene_id)
        
        is_global = scene_id is None
        scope_desc = "整个剧本" if is_global else f"场景'{target_scenes[0].setting}'"
        
        system_prompt = f"""你是一位专业的AI配音导演。请为以下{scope_desc}中的每句台词：
1. {'分析整体情绪弧线' if is_global else '分析该场景的情绪基调'}
2. 按语义将台词切分为分词（如果需要）
3. 为每个分词编写导演指令（情绪、语速、语气）
4. 识别需要后期处理的效果点（停顿、气息、音量变化）

输出JSON格式：
{{
  {"overall_arc": "整体情绪弧线描述," if is_global else "scene_arc": "场景情绪弧线描述,"}
  "scenes": [
    {{
      "scene_id": "...",
      "lines": [
        {{
          "line_id": "...",
          "segments": [
            {{
              "text": "分词文本",
              "instruction": "导演指令",
              "speed_ratio": 1.0,
              "effects": [{{"type": "...", "params": {{}}}}]
            }}
          ]
        }}
      ]
    }}
  ]
}}"""
        
        response = llm.chat(
            messages=[
                LLMMessage(role="system", content=system_prompt),
                LLMMessage(role="user", content=script_desc)
            ],
            temperature=0.2,
            response_format={"type": "json_object"}
        )
        
        result = json.loads(response.content)
        
        # 将解析结果应用到项目中
        parsed_count = 0
        for scene_data in result.get("scenes", []):
            scene = next((s for s in current_project.scenes if s.id == scene_data.get("scene_id")), None)
            if scene:
                for line_data in scene_data.get("lines", []):
                    line = next((l for l in scene.lines if l.id == line_data.get("line_id")), None)
                    if line and line_data.get("segments"):
                        first_seg = line_data["segments"][0]
                        line.instruction = first_seg.get("instruction", "")
                        line.speedRatio = first_seg.get("speed_ratio", 1.0)
                        line.effects = first_seg.get("effects", [])
                        line.status = "pending"
                        parsed_count += 1
        
        return {
            "success": True,
            "scope": "global" if is_global else "scene",
            "scene_id": scene_id,
            "parsed_count": parsed_count,
            "overall_arc": result.get("overall_arc", result.get("scene_arc", "")),
            "project": current_project.model_dump()
        }
        
    except Exception as e:
        raise HTTPException(500, f"AI解析失败: {str(e)}")

# ───────────────────────────────────────────────
# TTS合成API
# ───────────────────────────────────────────────

@app.post("/api/tts/synthesize")
def synthesize(data: Dict):
    """单句TTS合成"""
    text = data.get("text", "")
    instruction = data.get("instruction", "")
    voice_id = data.get("voiceId")
    speed = data.get("speed", 1.0)
    effects_data = data.get("effects", [])
    
    if not text:
        raise HTTPException(400, "Text is required")
    
    try:
        engine = get_tts_engine()
        result = engine.synthesize(text, instruction, voice_id, speed)
        
        if not result.success or not result.audio_data:
            raise HTTPException(500, f"TTS合成失败: {result.error_msg}")
        
        # 后期处理
        if effects_data:
            from src.models.schemas import PostEffect, EffectType
            post = PostProcessor()
            effects = []
            for ef in effects_data:
                try:
                    effects.append(PostEffect(
                        effect_type=EffectType(ef["type"]),
                        params=ef.get("params", {})
                    ))
                except:
                    pass
            result.audio_data = post.process(result.audio_data, effects, result.format)
        
        # 保存到临时文件
        suffix = ".wav" if result.format == "wav" else ".mp3"
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as f:
            f.write(result.audio_data)
            audio_path = f.name
        
        task_id = result.task_id
        audio_cache[task_id] = audio_path
        
        return {
            "success": True,
            "task_id": task_id,
            "duration": result.duration_sec,
            "audio_url": f"/api/audio/{task_id}"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"合成失败: {str(e)}")

@app.get("/api/audio/{task_id}")
def get_audio(task_id: str):
    """获取音频文件"""
    path = audio_cache.get(task_id)
    if not path or not os.path.exists(path):
        raise HTTPException(404, "Audio not found")
    
    media_type = "audio/wav" if path.endswith(".wav") else "audio/mpeg"
    return FileResponse(path, media_type=media_type)

# ───────────────────────────────────────────────
# 导出API
# ───────────────────────────────────────────────

@app.post("/api/export")
def export_project():
    """导出项目（返回时间轴标记JSON）"""
    global current_project
    if current_project is None:
        raise HTTPException(400, "No project to export")
    
    # 计算时间轴
    timeline = []
    current_time = 0.0
    
    for scene in current_project.scenes:
        timeline.append({
            "time": round(current_time, 2),
            "type": "scene_start",
            "label": scene.setting
        })
        
        for line in scene.lines:
            duration = line.duration or 2.0
            timeline.append({
                "time": round(current_time, 2),
                "type": "line",
                "character": line.characterId,
                "text": line.text,
                "duration": round(duration, 2),
                "instruction": line.instruction or ""
            })
            current_time += duration + (line.pauseAfterSec or 0.3)
        
        current_time += 1.0
    
    return {
        "project": current_project.model_dump(),
        "timeline": timeline,
        "total_duration": round(current_time, 2)
    }

# ───────────────────────────────────────────────
# 健康检查
# ───────────────────────────────────────────────

@app.get("/api/health")
def health():
    llm_ready = bool(os.environ.get("DEEPSEEK_API_KEY"))
    tts_ready = bool(os.environ.get("DASHSCOPE_API_KEY"))
    return {
        "status": "ok",
        "llm": "ready" if llm_ready else "not_configured",
        "tts": "ready" if tts_ready else "not_configured"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)


# ───────────────────────────────────────────────
# 剧本上传与解析API
# ───────────────────────────────────────────────

def read_script_file(file: UploadFile) -> str:
    """读取剧本文件内容（支持md和docx）"""
    filename = file.filename or ""
    content = file.file.read()
    
    if filename.lower().endswith('.md'):
        return content.decode('utf-8')
    
    elif filename.lower().endswith('.docx'):
        from docx import Document
        import io
        doc = Document(io.BytesIO(content))
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        return "\n\n".join(paragraphs)
    
    else:
        # 尝试作为纯文本读取
        try:
            return content.decode('utf-8')
        except UnicodeDecodeError:
            raise HTTPException(400, "不支持的文件格式，请上传 .md 或 .docx 文件")


@app.post("/api/script/upload")
def upload_script(file: UploadFile = File(...)):
    """上传剧本文件，返回文本内容"""
    try:
        text = read_script_file(file)
        return {
            "success": True,
            "filename": file.filename,
            "text": text,
            "char_count": len(text)
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"文件读取失败: {str(e)}")


@app.post("/api/script/parse-from-text")
def parse_script_from_text(data: Dict):
    """
    从文本解析剧本结构
    
    调用LLM分析剧本文本，自动提取角色、场景、台词
    """
    global current_project
    text = data.get("text", "")
    project_title = data.get("title", "未命名项目")
    
    if not text or len(text.strip()) < 10:
        raise HTTPException(400, "剧本文本太短或为空")
    
    try:
        llm = get_llm()
        
        system_prompt = """你是一位专业的AI配音导演和剧本分析师。

你的任务是将用户上传的原始剧本文本，解析为结构化的广播剧/有声书剧本。

请仔细分析文本，提取以下信息：

1. **角色**：识别所有说话角色，为每个角色生成：
   - name: 角色名
   - description: 声音画像描述（性别、年龄、性格、声线特征）
   - voiceId: 音色ID，使用 "alloy" 作为默认值
   - color: 颜色，从以下列表按顺序分配：#7170ff, #5e6ad2, #27a644, #0ea5e9, #f59e0b, #ef4444, #ec4898, #8b5cf6, #14b8a6

2. **场景**：将剧本按场景切分，每个场景包含：
   - setting: 场景名称/地点
   - atmosphere: 氛围描述（如"压抑、紧张"）

3. **台词**：每个场景中的每句台词包含：
   - characterId: 说话角色的ID（与角色列表对应，用 char-1, char-2...）
   - text: 台词文本
   - stageDirection: 舞台指示（情绪、动作、语气等，从原文提取或推断）
   - isNarration: 是否为旁白（true/false）
   - pauseAfterSec: 说完后的停顿时间（秒，根据上下文推断，默认0.5）

**解析规则**：
- 如果文本是小说/叙事体，将叙述部分转为旁白，对话部分转为角色台词
- 如果文本已经是剧本格式，直接提取角色和台词
- 如果舞台指示不明确，根据上下文推断合适的情绪描述
- 旁白用于场景描述、心理活动、环境描写

**输出JSON格式**：
{
  "title": "剧本标题",
  "specialRequirements": "整体特殊要求",
  "characters": [
    {
      "id": "char-1",
      "name": "角色名",
      "voiceId": "alloy",
      "description": "声音画像",
      "color": "#7170ff"
    }
  ],
  "scenes": [
    {
      "id": "scene-1",
      "setting": "场景名称",
      "atmosphere": "氛围",
      "lines": [
        {
          "id": "line-1",
          "characterId": "char-1",
          "text": "台词内容",
          "stageDirection": "舞台指示",
          "isNarration": false,
          "pauseAfterSec": 0.5
        }
      ]
    }
  ]
}"""
        
        # 截断过长的文本（DeepSeek上下文限制）
        max_chars = 15000
        if len(text) > max_chars:
            text = text[:max_chars] + "\n\n[文本已截断...]"
        
        response = llm.chat(
            messages=[
                LLMMessage(role="system", content=system_prompt),
                LLMMessage(role="user", content=f"请解析以下剧本：\n\n{text}")
            ],
            temperature=0.2,
            response_format={"type": "json_object"}
        )
        
        result = json.loads(response.content)
        
        # 创建新项目
        characters = [CharacterData(**c) for c in result.get("characters", [])]
        scenes = []
        for s in result.get("scenes", []):
            lines = [LineData(**l) for l in s.get("lines", [])]
            scenes.append(SceneData(
                id=s.get("id", f"scene-{len(scenes)+1}"),
                setting=s.get("setting", "新场景"),
                atmosphere=s.get("atmosphere", ""),
                lines=lines
            ))
        
        current_project = ProjectData(
            id="project-auto",
            title=result.get("title", project_title),
            specialRequirements=result.get("specialRequirements", ""),
            characters=characters,
            scenes=scenes
        )
        
        return {
            "success": True,
            "project": current_project.model_dump(),
            "stats": {
                "character_count": len(characters),
                "scene_count": len(scenes),
                "line_count": sum(len(s.lines) for s in scenes)
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"剧本解析失败: {str(e)}")


