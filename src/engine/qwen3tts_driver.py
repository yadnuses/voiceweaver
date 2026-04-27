"""
Qwen3-TTS-Instruct-Flash 驱动实现

特点:
- HTTP调用（REST API）
- instructions复数 + optimize_instructions=True
- 有系统音色（alloy/echo等）
- 导演指令可达70分效果
- 长指令后半段可能失效
"""

import json
import time
import requests
from typing import Optional, List
from .tts_engine import TTSEngine, TTSResult


class Qwen3TTSDriver(TTSEngine):
    """Qwen3-TTS-Instruct-Flash 驱动"""

    def __init__(self, api_key: str, default_voice: str = "alloy"):
        super().__init__(api_key)
        self.name = "qwen3-tts-instruct-flash"
        self.default_voice = default_voice
        self.api_url = "https://dashscope.aliyuncs.com/api/v1/services/aigc/multimodal-generation/generation"

    def synthesize(self, text: str, instruction: str,
                   voice_id: Optional[str] = None,
                   speed: float = 1.0) -> TTSResult:
        """
        单句合成（HTTP REST）
        """
        task_id = f"qwen3_{int(time.time()*1000)}"
        voice = voice_id or self.default_voice
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        # qwen3-tts-instruct-flash 不支持自定义 voice 参数
        # instructions 必须是数组格式
        # 音频在 output.audio.url 中返回
        payload = {
            "model": "qwen3-tts-instruct-flash",
            "input": {
                "text": text
            },
            "parameters": {
                "instructions": [instruction] if instruction else [],
                "optimize_instructions": True
            }
        }
        
        try:
            resp = requests.post(
                self.api_url,
                headers=headers,
                json=payload,
                timeout=60
            )
            
            if resp.status_code != 200:
                return TTSResult(
                    task_id=task_id,
                    success=False,
                    error_msg=f"HTTP {resp.status_code}: {resp.text}",
                    engine_name=self.name
                )
            
            data = resp.json()
            
            # 检查错误
            if "code" in data and data.get("code") != "":
                return TTSResult(
                    task_id=task_id,
                    success=False,
                    error_msg=f"API错误: {data.get('message', '未知错误')}",
                    engine_name=self.name
                )
            
            # 提取音频
            output = data.get("output", {})
            audio_info = output.get("audio", {})
            audio_url = audio_info.get("url")
            
            if not audio_url:
                audio_url = output.get("audio_url")
            
            if not audio_url:
                choices = output.get("choices", [])
                if choices:
                    audio_url = choices[0].get("message", {}).get("audio", {}).get("url")
            
            if audio_url:
                # 下载音频
                audio_resp = requests.get(audio_url, timeout=30)
                if audio_resp.status_code == 200:
                    audio_data = audio_resp.content
                    duration = self.estimate_duration(text, speed)
                    return TTSResult(
                        task_id=task_id,
                        audio_data=audio_data,
                        sample_rate=24000,
                        format="wav",
                        duration_sec=duration,
                        success=True,
                        engine_name=self.name
                    )
                else:
                    return TTSResult(
                        task_id=task_id,
                        success=False,
                        error_msg=f"音频下载失败: HTTP {audio_resp.status_code}",
                        engine_name=self.name
                    )
            else:
                return TTSResult(
                    task_id=task_id,
                    success=False,
                    error_msg=f"API返回中未找到音频URL，原始响应: {json.dumps(data, ensure_ascii=False)[:200]}",
                    engine_name=self.name
                )
                
        except requests.Timeout:
            return TTSResult(
                task_id=task_id,
                success=False,
                error_msg="请求超时",
                engine_name=self.name
            )
        except Exception as e:
            return TTSResult(
                task_id=task_id,
                success=False,
                error_msg=str(e),
                engine_name=self.name
            )

    def synthesize_batch(self, texts: List[str], instructions: List[str],
                         voice_id: Optional[str] = None,
                         speed: float = 1.0) -> List[TTSResult]:
        """串行批量合成（HTTP不支持长连接复用）"""
        results = []
        for text, instruction in zip(texts, instructions):
            result = self.synthesize(text, instruction, voice_id, speed)
            results.append(result)
        return results

    def is_available(self) -> bool:
        """简单连通性测试"""
        try:
            resp = requests.get(
                "https://dashscope.aliyuncs.com",
                timeout=5
            )
            return resp.status_code < 500
        except Exception:
            return False
