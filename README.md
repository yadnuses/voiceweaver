[README.md](https://github.com/user-attachments/files/27136786/README.md)
# VoiceWeaver

> AI配音导演工作台。上传剧本，AI自动识别角色、场景和台词，一键生成多角色对话音频。

## 预览

![界面预览](web/screenshot.png)# VoiceWeaver

> AI配音导演工作台。上传剧本，AI自动识别角色、场景和台词，一键生成多角色对话音频。
>
> AI Dubbing Director Workbench. Upload a script, and AI automatically identifies characters, scenes, and lines. Generate multi-role dialogue audio in one click.

## 核心功能 / Core Features

- **剧本上传与AI解析**：支持 Markdown / Word 格式，AI自动提取角色、场景、台词
- **角色音色自动匹配**：根据角色描述，从12款Sambert预设音色中智能匹配最合适的声线
- **台词级导演指令**：AI为每句台词生成情绪、语速、停顿等导演指令
- **一键试听与合成**：点击台词即可用角色音色合成并播放
- **多轨时间轴**：可视化展示各角色对话的时间分布
- **音频导出**：合成完成后导出多轨音频（每角色独立音轨）

- **Script Upload & AI Parsing**: Supports Markdown / Word format. AI automatically extracts characters, scenes, and lines.
- **Auto Voice Matching**: Intelligently matches the most suitable voice from 12 Sambert preset voices based on character descriptions.
- **Line-Level Direction**: AI generates emotion, speed, and pause instructions for each line.
- **One-Click Preview & Synthesis**: Click a line to synthesize and play it with the character's voice.
- **Multi-Track Timeline**: Visualize the time distribution of each character's dialogue.
- **Audio Export**: Export multi-track audio after synthesis (independent track per character).

## 技术栈 / Tech Stack

| 层级 / Layer | 技术 / Technology |
|:---|:---|
| 前端 / Frontend | React 19 + Tailwind CSS v4 + Vite + Zustand |
| 后端 / Backend | FastAPI + Python 3.11 |
| LLM | DeepSeek（剧本解析、音色匹配 / Script parsing, voice matching） |
| TTS | DashScope Sambert 系列（12款中文音色 / 12 Chinese voices） |

## 快速开始 / Quick Start

### 1. 环境准备 / Environment Setup

```bash
# 克隆项目 / Clone the project
git clone https://github.com/yourname/voiceweaver.git
cd voiceweaver

# 后端依赖 / Backend dependencies
pip install -r requirements.txt

# 前端依赖 / Frontend dependencies
cd web
npm install
```

### 2. 配置 API Key / Configure API Keys

```bash
# 复制配置模板 / Copy the config template
cp .env.example .env

# 编辑 .env，填入你的 API Key
# DEEPSEEK_API_KEY: https://platform.deepseek.com/
# DASHSCOPE_API_KEY: https://dashscope.console.aliyun.com/
```

### 3. 启动服务 / Start Services

```bash
# 终端1: 启动后端 / Terminal 1: Start backend
cd /项目根目录 /project-root
PYTHONPATH=. python -m uvicorn src.api.server:app --host 0.0.0.0 --port 8000 --reload

# 终端2: 启动前端 / Terminal 2: Start frontend
cd web
npm run dev
```

浏览器打开 / Open in browser: http://localhost:8080

## 音色库 / Voice Library

内置12款Sambert中文音色 / 12 built-in Sambert Chinese voices:

| 音色 / Voice | 性别 / Gender | 年龄段 / Age | 风格 / Style |
|:---|:---:|:---:|:---|
| 知远 Zhiyuan | 男 Male | 青年 Young | 沉稳、磁性、偏低音 Calm, magnetic, low |
| 知达 Zhida | 男 Male | 青年 Young | 干练、清亮、理性 Capable, clear, rational |
| 知书 Zhishu | 男 Male | 中年 Middle | 浑厚、儒雅、讲故事感 Rich, scholarly, storytelling |
| 知飞 Zhifei | 男 Male | 青年 Young | 明亮、热血、力量感 Bright, passionate, powerful |
| 知楠 Zhinan | 男 Male | 青年 Young | 温暖、阳光、少年感 Warm, sunny, youthful |
| 知初 Zhichu | 女 Female | 青年 Young | 柔和、清新、细腻 Soft, fresh, delicate |
| 知明 Zhiming | 女 Female | 青年 Young | 知性、优雅、温润 Intellectual, elegant, warm |
| 知Stella | 女 Female | 青年 Young | 甜美、清脆、元气 Sweet, crisp, energetic |
| 知墨 Zhimo | 女 Female | 青年 Young | 清冷、文艺、低沉 Cool, artistic, low |
| 知雅 Zhiya | 女 Female | 青年 Young | 高雅、温柔、知性 Graceful, gentle, intellectual |
| 知静 Zhijing | 女 Female | 中年 Middle | 沉稳、安静、可靠 Steady, quiet, reliable |
| 知颖 Zhiying | 女 Female | 青年 Young | 聪慧、灵动、活泼 Smart, lively, active |

## 使用流程 / Workflow

```
1. 上传剧本 (.md / .docx)                Upload script (.md / .docx)
      ↓                                          ↓
2. AI自动解析 → 角色 / 场景 / 台词         AI auto-parses → Characters / Scenes / Lines
      ↓                                          ↓
3. AI自动匹配音色 → 为每个角色挑选声线      AI matches voice → Picks voice for each character
      ↓                                          ↓
4. AI生成导演指令 → 情绪、语速、停顿         AI generates direction → Emotion, speed, pause
      ↓                                          ↓
5. 试听 / 调整 / 重新合成                  Preview / Adjust / Re-synthesize
      ↓                                          ↓
6. 导出多轨音频                            Export multi-track audio
```

## 项目结构 / Project Structure

```
.
├── src/                          # 后端 / Backend
│   ├── api/server.py            # FastAPI 服务 / Service
│   ├── engine/                   # TTS 引擎 / Engine
│   │   ├── sambert_driver.py   # Sambert TTS 驱动 / Driver
│   │   ├── tts_engine.py       # 引擎抽象基类 / Abstract base class
│   │   └── post_processor.py   # 音频后期处理 / Post-processing
│   ├── llm/                      # LLM 引擎 / Engine
│   │   ├── openai_llm.py       # DeepSeek 适配 / Adapter
│   │   └── llm_engine.py       # 抽象接口 / Abstract interface
│   ├── voice_library/            # 音色库 / Voice library
│   │   ├── voice_presets.yaml  # 12款音色元数据 / 12 voice metadata
│   │   ├── voice_library.py    # 音色管理 / Management
│   │   └── matcher.py          # LLM语义匹配 / Semantic matching
│   ├── parser/                   # 剧本解析 / Script parsing
│   ├── orchestrator/             # 时间轴编排 / Timeline orchestration
│   └── exporter/                 # 音频导出 / Audio export
├── web/                          # 前端 / Frontend
│   ├── src/
│   │   ├── components/          # UI组件 / Components
│   │   ├── store/               # Zustand状态管理 / State management
│   │   └── api/client.ts       # API客户端 / Client
│   └── package.json
├── examples/                     # 示例剧本 / Example scripts
└── requirements.txt
```

## 扩展 / Extension

新增TTS引擎只需实现 `TTSEngine` 抽象基类：

To add a new TTS engine, simply implement the `TTSEngine` abstract base class:

```python
from src.engine.tts_engine import TTSEngine, TTSResult

class MyTTSEngine(TTSEngine):
    def synthesize(self, text, instruction, voice_id=None, speed=1.0):
        # 你的实现 / Your implementation
        return TTSResult(task_id="...", audio_data=b"...", success=True)
```

然后在 `src/api/server.py` 的 `get_tts_engine()` 中添加调度即可。

Then add it to the `get_tts_engine()` dispatcher in `src/api/server.py`.

## License

[MIT + NO CLAUDE License (MITNC-1.0)](LICENSE)


## 核心功能

- **剧本上传与AI解析**：支持 Markdown / Word 格式，AI自动提取角色、场景、台词
- **角色音色自动匹配**：根据角色描述，从12款Sambert预设音色中智能匹配最合适的声线
- **台词级导演指令**：AI为每句台词生成情绪、语速、停顿等导演指令
- **一键试听与合成**：点击台词即可用角色音色合成并播放
- **多轨时间轴**：可视化展示各角色对话的时间分布
- **音频导出**：合成完成后导出多轨音频（每角色独立音轨）

## 技术栈

| 层级 | 技术 |
|:---|:---|
| 前端 | React 19 + Tailwind CSS v4 + Vite + Zustand |
| 后端 | FastAPI + Python 3.11 |
| LLM | DeepSeek（剧本解析、音色匹配） |
| TTS | DashScope Sambert 系列（12款中文音色） |

## 快速开始

### 1. 环境准备

```bash
# 克隆项目
git clone https://github.com/yourname/voiceweaver.git
cd voiceweaver

# 后端依赖
pip install -r requirements.txt

# 前端依赖
cd web
npm install
```

### 2. 配置 API Key

```bash
# 复制配置模板
cp .env.example .env

# 编辑 .env，填入你的 API Key
# DEEPSEEK_API_KEY: https://platform.deepseek.com/
# DASHSCOPE_API_KEY: https://dashscope.console.aliyun.com/
```

### 3. 启动服务

```bash
# 终端1: 启动后端
cd /项目根目录
PYTHONPATH=. python -m uvicorn src.api.server:app --host 0.0.0.0 --port 8000 --reload

# 终端2: 启动前端
cd web
npm run dev
```

浏览器打开 http://localhost:8080 即可使用。

## 音色库

内置12款Sambert中文音色：

| 音色 | 性别 | 年龄段 | 风格 |
|:---|:---:|:---:|:---|
| 知远 | 男 | 青年 | 沉稳、磁性、偏低音 |
| 知达 | 男 | 青年 | 干练、清亮、理性 |
| 知书 | 男 | 中年 | 浑厚、儒雅、讲故事感 |
| 知飞 | 男 | 青年 | 明亮、热血、力量感 |
| 知楠 | 男 | 青年 | 温暖、阳光、少年感 |
| 知初 | 女 | 青年 | 柔和、清新、细腻 |
| 知明 | 女 | 青年 | 知性、优雅、温润 |
| 知Stella | 女 | 青年 | 甜美、清脆、元气 |
| 知墨 | 女 | 青年 | 清冷、文艺、低沉 |
| 知雅 | 女 | 青年 | 高雅、温柔、知性 |
| 知静 | 女 | 中年 | 沉稳、安静、可靠 |
| 知颖 | 女 | 青年 | 聪慧、灵动、活泼 |

## 使用流程

```
1. 上传剧本 (.md / .docx)
      ↓
2. AI自动解析 → 角色 / 场景 / 台词
      ↓
3. AI自动匹配音色 → 为每个角色挑选声线
      ↓
4. AI生成导演指令 → 每句台词的情绪、语速、停顿
      ↓
5. 试听 / 调整 / 重新合成
      ↓
6. 导出多轨音频
```

## 项目结构

```
.
├── src/                          # 后端
│   ├── api/server.py            # FastAPI 服务
│   ├── engine/                   # TTS 引擎
│   │   ├── sambert_driver.py   # Sambert TTS 驱动
│   │   ├── tts_engine.py       # 引擎抽象基类
│   │   └── post_processor.py   # 音频后期处理
│   ├── llm/                      # LLM 引擎
│   │   ├── openai_llm.py       # DeepSeek 适配
│   │   └── llm_engine.py       # 抽象接口
│   ├── voice_library/            # 音色库
│   │   ├── voice_presets.yaml  # 12款音色元数据
│   │   ├── voice_library.py    # 音色管理
│   │   └── matcher.py          # LLM语义匹配
│   ├── parser/                   # 剧本解析
│   ├── orchestrator/             # 时间轴编排
│   └── exporter/                 # 音频导出
├── web/                          # 前端
│   ├── src/
│   │   ├── components/          # UI组件
│   │   ├── store/               # Zustand状态管理
│   │   └── api/client.ts       # API客户端
│   └── package.json
├── examples/                     # 示例剧本
└── requirements.txt
```

## 扩展：接入新的TTS引擎

新增引擎只需实现 `TTSEngine` 抽象基类：

```python
from src.engine.tts_engine import TTSEngine, TTSResult

class MyTTSEngine(TTSEngine):
    def synthesize(self, text, instruction, voice_id=None, speed=1.0):
        # 你的实现
        return TTSResult(task_id="...", audio_data=b"...", success=True)
```

然后在 `src/api/server.py` 的 `get_tts_engine()` 中添加调度即可。

## License

[MIT + NO CLAUDE License (MITNC-1.0)](LICENSE)
