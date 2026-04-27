"""
CosyVoice-v3.5-plus 驱动实现

特点:
- WebSocket实时流式合成
- instruction单数，≤100字符（汉字算2字符）
- 无系统音色，必须使用自定义voice_id
- 音质优于qwen3-tts
"""

import json
import time
import base64
from typing import Optional, List
from .tts_engine import TTSEngine, TTSResult


class CosyVoiceDriver(TTSEngine):
    """CosyVoice-v3.5-plus 驱动"""

    def __init__(self, api_key: str, voice_id: str):
        super().__init__(api_key)
        self.name = "cosyvoice-v3.5-plus"
        self.voice_id = voice_id
        self.ws_url = "wss://dashscope.aliyuncs.com/api-ws/v1/inference"
        self._ws = None

    def _check_instruction_length(self, instruction: str) -> str:
        """
        检查指令长度，cosyvoice限制100字符（汉字算2字符）
        超长则截断并保留核心词
        """
        def char_count(s):
            return sum(2 if ord(c) > 127 else 1 for c in s)
        
        if char_count(instruction) <= 100:
            return instruction
        
        # 超长截断：保留前50个字符（按混合计数）
        result = ""
        count = 0
        for c in instruction:
            cc = 2 if ord(c) > 127 else 1
            if count + cc > 98:  # 留2字符余量
                break
            result += c
            count += cc
        return result + "。"

    def synthesize(self, text: str, instruction: str,
                   voice_id: Optional[str] = None,
                   speed: float = 1.0) -> TTSResult:
        """
        单句合成（WebSocket流式）
        """
        import websocket
        
        vid = voice_id or self.voice_id
        if not vid:
            return TTSResult(
                task_id="",
                success=False,
                error_msg="CosyVoice必须使用自定义voice_id，请先创建音色",
                engine_name=self.name
            )
        
        # 指令长度检查
        instruction = self._check_instruction_length(instruction)
        
        # 构建WebSocket请求
        header = {
            "Authorization": f"Bearer {self.api_key}",
            "X-DashScope-DataInspection": "disable"
        }
        
        task_id = f"cosy_{int(time.time()*1000)}"
        
        # 合成参数
        payload = {
            "header": {
                "action": "run",
                "task_id": task_id,
                "streaming": True
            },
            "payload": {
                "model": "cosyvoice-v3.5-plus",
                "task": "tts",
                "input": {
                    "text": text,
                    "voice": vid
                },
                "parameters": {
                    "instruction": instruction,
                    "sample_rate": 24000,
                    "format": "wav"
                }
            }
        }
        
        audio_chunks = []
        error_msg = None
        
        try:
            ws = websocket.create_connection(
                self.ws_url,
                header=[f"{k}: {v}" for k, v in header.items()],
                timeout=60
            )
            
            # 发送任务
            ws.send(json.dumps(payload))
            
            # 接收流式响应
            while True:
                try:
                    msg = ws.recv()
                    if isinstance(msg, bytes):
                        audio_chunks.append(msg)
                    else:
                        data = json.loads(msg)
                        # 检查是否有错误
                        if "header" in data and data["header"].get("event") == "error":
                            error_msg = data.get("payload", {}).get("message", "未知错误")
                            break
                        # 检查是否完成
                        if "header" in data and data["header"].get("event") == "finished":
                            break
                except websocket.WebSocketTimeoutException:
                    break
            
            ws.close()
            
            if error_msg:
                return TTSResult(
                    task_id=task_id,
                    success=False,
                    error_msg=error_msg,
                    engine_name=self.name
                )
            
            # 合并音频数据
            audio_data = b"".join(audio_chunks)
            
            # 估算时长（从数据大小粗略估算，wav格式）
            # wav头部44字节，每秒约48000字节（24kHz, 16bit, mono）
            if len(audio_data) > 44:
                duration = (len(audio_data) - 44) / 48000
            else:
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
        """串行批量合成（WebSocket不支持真正的并行连接池）"""
        results = []
        for text, instruction in zip(texts, instructions):
            result = self.synthesize(text, instruction, voice_id, speed)
            results.append(result)
        return results

    def is_available(self) -> bool:
        """简单连通性测试"""
        try:
            import websocket
            ws = websocket.create_connection(
                self.ws_url,
                header=[f"Authorization: Bearer {self.api_key}"],
                timeout=5
            )
            ws.close()
            return True
        except Exception:
            return False
