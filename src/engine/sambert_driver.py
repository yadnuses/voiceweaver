"""
Sambert 驱动实现

特点:
- 基于 dashscope SpeechSynthesizer
- 每个模型对应一个固定说话人（单音色模型）
- 切换音色通过切换 model 名称实现
- 12款可用音色，覆盖男女声多种风格

使用方式:
  voice_id 直接传入 sambert 模型名称，如 "sambert-zhiyuan-v1"
  或通过 VoiceLibrary 将语义ID映射为模型名称
"""

import time
from typing import Optional, List
from .tts_engine import TTSEngine, TTSResult


class SambertDriver(TTSEngine):
    """DashScope Sambert 系列 TTS 驱动"""

    # 默认音色映射（当 voice_id 是音色库语义ID时，自动映射为模型名称）
    VOICE_ID_TO_MODEL = {
        "zhiyuan": "sambert-zhiyuan-v1",
        "zhida": "sambert-zhida-v1",
        "zhishu": "sambert-zhishu-v1",
        "zhifei": "sambert-zhifei-v1",
        "zhinan": "sambert-zhinan-v1",
        "zhichu": "sambert-zhichu-v1",
        "zhiming": "sambert-zhiming-v1",
        "zhistella": "sambert-zhistella-v1",
        "zhimo": "sambert-zhimo-v1",
        "zhiya": "sambert-zhiya-v1",
        "zhijing": "sambert-zhijing-v1",
        "zhiying": "sambert-zhiying-v1",
    }

    def __init__(self, api_key: str, default_voice: str = "sambert-zhiyuan-v1"):
        super().__init__(api_key)
        self.name = "sambert"
        self.default_voice = default_voice
        # 初始化 dashscope
        import dashscope
        dashscope.api_key = api_key
        self._dashscope = dashscope

    def _resolve_model(self, voice_id: Optional[str]) -> str:
        """将 voice_id 解析为 sambert 模型名称"""
        if not voice_id:
            return self.default_voice
        # 如果是语义ID（如 "zhiyuan"），映射为模型名称
        if voice_id in self.VOICE_ID_TO_MODEL:
            return self.VOICE_ID_TO_MODEL[voice_id]
        # 如果已经是模型名称，直接使用
        if voice_id.startswith("sambert-"):
            return voice_id
        # 回退到默认
        return self.default_voice

    def synthesize(self, text: str, instruction: str,
                   voice_id: Optional[str] = None,
                   speed: float = 1.0) -> TTSResult:
        """
        单句合成（HTTP同步）
        
        Args:
            text: 要合成的文本
            instruction: 导演指令（sambert不支持，忽略）
            voice_id: 音色ID或sambert模型名称
            speed: 语速倍率（sambert不支持，忽略）
        """
        task_id = f"sambert_{int(time.time()*1000)}"
        model = self._resolve_model(voice_id)

        try:
            from dashscope.audio.tts import SpeechSynthesizer

            result = SpeechSynthesizer.call(
                model=model,
                text=text,
                format="wav"
            )

            audio_data = result.get_audio_data()

            if audio_data and len(audio_data) > 0:
                # 估算时长: wav格式，24kHz, 16bit, mono = 48000 bytes/sec
                duration = len(audio_data) / 48000 if len(audio_data) > 44 else self.estimate_duration(text, speed)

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
                resp = result.get_response()
                msg = "TTS合成返回空音频"
                if hasattr(resp, 'get'):
                    msg = resp.get('message', msg)
                elif hasattr(resp, 'message'):
                    msg = resp.message
                return TTSResult(
                    task_id=task_id,
                    success=False,
                    error_msg=msg,
                    engine_name=self.name
                )

        except Exception as e:
            return TTSResult(
                task_id=task_id,
                success=False,
                error_msg=f"{self.name}合成异常: {str(e)}",
                engine_name=self.name
            )

    def synthesize_batch(self, texts: List[str], instructions: List[str],
                         voice_id: Optional[str] = None,
                         speed: float = 1.0) -> List[TTSResult]:
        """串行批量合成"""
        results = []
        for text, instruction in zip(texts, instructions):
            result = self.synthesize(text, instruction, voice_id, speed)
            results.append(result)
        return results

    def is_available(self) -> bool:
        """简单连通性测试"""
        try:
            from dashscope.audio.tts import SpeechSynthesizer
            result = SpeechSynthesizer.call(
                model="sambert-zhichu-v1",
                text="测试",
                format="wav"
            )
            return result.get_audio_data() is not None and len(result.get_audio_data()) > 0
        except Exception:
            return False
