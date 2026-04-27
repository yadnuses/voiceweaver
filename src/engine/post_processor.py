"""
后期处理器 —— 声明式音频效果执行引擎

职责:
- 接收TTSTask中的effects列表
- 使用sox/ffmpeg执行精确的音频处理
- 处理TTS引擎无法实现的控制（停顿、音量动态、气声等）

设计原则:
- 声明式: 用户描述意图，引擎自动选择最佳参数
- 可扩展: 新增效果只需添加处理方法
- 链式: 多个效果按顺序应用
"""

import os
import subprocess
import tempfile
import wave
import struct
import math
from typing import List, Optional
from pathlib import Path

from ..models.schemas import PostEffect, EffectType


class PostProcessor:
    """后期处理引擎"""

    def __init__(self, sample_rate: int = 24000, bit_depth: int = 16):
        self.sample_rate = sample_rate
        self.bit_depth = bit_depth
        self.channels = 1  # mono
        
        # 检查sox是否可用
        self.sox_available = self._check_sox()
        # 检查ffmpeg是否可用
        self.ffmpeg_available = self._check_ffmpeg()

    def _check_sox(self) -> bool:
        """检查sox是否安装"""
        try:
            subprocess.run(["sox", "--version"], capture_output=True, check=True)
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False

    def _check_ffmpeg(self) -> bool:
        """检查ffmpeg是否安装"""
        try:
            subprocess.run(["ffmpeg", "-version"], capture_output=True, check=True)
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False

    def process(self, audio_data: bytes, effects: List[PostEffect],
                input_format: str = "wav") -> bytes:
        """
        对音频数据应用一系列后期效果
        
        Args:
            audio_data: 原始音频二进制数据
            effects: 效果列表（按顺序应用）
            input_format: 输入格式 wav/mp3
        
        Returns:
            处理后的音频二进制数据
        """
        if not effects:
            return audio_data
        
        # 确保输入是wav格式
        if input_format == "mp3":
            audio_data = self._mp3_to_wav(audio_data)
        
        # 逐个应用效果
        current_data = audio_data
        for effect in effects:
            current_data = self._apply_effect(current_data, effect)
        
        return current_data

    def _apply_effect(self, audio_data: bytes, effect: PostEffect) -> bytes:
        """应用单个效果"""
        handler = {
            EffectType.SILENCE_INSERT: self._effect_silence_insert,
            EffectType.VOLUME_ENVELOPE: self._effect_volume_envelope,
            EffectType.BREATH_OVERLAY: self._effect_breath_overlay,
            EffectType.TREMBLE: self._effect_tremble,
            EffectType.FADE_IN: self._effect_fade_in,
            EffectType.FADE_OUT: self._effect_fade_out,
            EffectType.REVERB: self._effect_reverb,
        }.get(effect.effect_type)
        
        if handler:
            return handler(audio_data, effect.params)
        return audio_data

    # ───────────────────────────────────────────────
    # 具体效果实现
    # ───────────────────────────────────────────────

    def _effect_silence_insert(self, audio_data: bytes, params: dict) -> bytes:
        """
        插入静音
        params: {duration: 秒, position: "before"/"after"/"whole"}
        """
        duration = params.get("duration", 1.0)
        position = params.get("position", "after")
        
        # 生成静音片段
        silence_samples = int(duration * self.sample_rate)
        silence_data = b"\x00\x00" * silence_samples  # 16bit silence
        
        if position == "before":
            return silence_data + audio_data
        elif position == "after":
            return audio_data + silence_data
        else:  # whole: 在首尾都插入
            return silence_data + audio_data + silence_data

    def _effect_volume_envelope(self, audio_data: bytes, params: dict) -> bytes:
        """
        音量包络
        params: {curve: "fade_in"/"fade_out"/"duck", amount: 0.0-1.0}
        """
        curve = params.get("curve", "fade_out")
        amount = params.get("amount", 0.3)
        
        # 解析wav获取样本
        samples = self._wav_to_samples(audio_data)
        if not samples:
            return audio_data
        
        n = len(samples)
        processed = []
        
        if curve == "fade_out":
            # 线性淡出
            for i, s in enumerate(samples):
                ratio = 1.0 - (i / n) * amount
                processed.append(int(s * ratio))
        elif curve == "fade_in":
            # 线性淡入
            for i, s in enumerate(samples):
                ratio = 1.0 - amount + (i / n) * amount
                processed.append(int(s * ratio))
        elif curve == "duck":
            # 中间压低（用于被打断的效果）
            half = n // 2
            for i, s in enumerate(samples):
                if i < half:
                    ratio = 1.0 - (i / half) * amount
                else:
                    ratio = 1.0 - amount + ((i - half) / half) * amount
                processed.append(int(s * max(ratio, 0.1)))
        
        return self._samples_to_wav(processed)

    def _effect_breath_overlay(self, audio_data: bytes, params: dict) -> bytes:
        """
        气息/哽咽叠加
        params: {intensity: "light"/"medium"/"heavy", position: "before"/"after"}
        
        由于我们没有真实的气息样本库，这里用合成的方式模拟：
        - 低频噪声 + 音量渐强 + 短促
        """
        intensity = params.get("intensity", "medium")
        position = params.get("position", "before")
        
        # 根据强度设置参数
        duration_map = {"light": 0.3, "medium": 0.5, "heavy": 0.8}
        amp_map = {"light": 0.05, "medium": 0.1, "heavy": 0.2}
        
        duration = duration_map.get(intensity, 0.5)
        amplitude = amp_map.get(intensity, 0.1)
        
        # 合成气息声（粉红噪声 + 包络）
        samples = int(duration * self.sample_rate)
        breath_samples = []
        
        import random
        random.seed(42)  # 可复现
        
        for i in range(samples):
            # 粉红噪声近似
            noise = random.uniform(-1, 1) * amplitude
            # 包络：渐强后快速减弱
            env = math.sin((i / samples) * math.pi) * 0.5 + 0.5
            breath_samples.append(int(noise * 32767 * env))
        
        breath_data = self._samples_to_wav(breath_samples)
        
        if position == "before":
            return breath_data + audio_data
        else:
            return audio_data + breath_data

    def _effect_tremble(self, audio_data: bytes, params: dict) -> bytes:
        """
        颤音加强
        params: {intensity: "light"/"medium"/"heavy", rate: 赫兹}
        
        用振幅调制模拟颤音效果
        """
        intensity = params.get("intensity", "medium")
        rate = params.get("rate", 7.0)  # 7Hz颤音频率
        
        depth_map = {"light": 0.03, "medium": 0.06, "heavy": 0.1}
        depth = depth_map.get(intensity, 0.06)
        
        samples = self._wav_to_samples(audio_data)
        if not samples:
            return audio_data
        
        processed = []
        for i, s in enumerate(samples):
            # 振幅调制
            mod = 1.0 + depth * math.sin(2 * math.pi * rate * i / self.sample_rate)
            processed.append(int(s * mod))
        
        return self._samples_to_wav(processed)

    def _effect_fade_in(self, audio_data: bytes, params: dict) -> bytes:
        """淡入"""
        duration = params.get("duration", 0.5)
        samples = self._wav_to_samples(audio_data)
        if not samples:
            return audio_data
        
        fade_samples = int(duration * self.sample_rate)
        processed = []
        for i, s in enumerate(samples):
            if i < fade_samples:
                ratio = i / fade_samples
            else:
                ratio = 1.0
            processed.append(int(s * ratio))
        
        return self._samples_to_wav(processed)

    def _effect_fade_out(self, audio_data: bytes, params: dict) -> bytes:
        """淡出"""
        duration = params.get("duration", 0.5)
        samples = self._wav_to_samples(audio_data)
        if not samples:
            return audio_data
        
        n = len(samples)
        fade_samples = int(duration * self.sample_rate)
        processed = []
        for i, s in enumerate(samples):
            if i >= n - fade_samples:
                ratio = (n - i) / fade_samples
            else:
                ratio = 1.0
            processed.append(int(s * ratio))
        
        return self._samples_to_wav(processed)

    def _effect_reverb(self, audio_data: bytes, params: dict) -> bytes:
        """
        混响（简化版，用多次衰减叠加模拟）
        params: {room_size: "small"/"medium"/"large", amount: 0.0-1.0}
        """
        room_size = params.get("room_size", "medium")
        amount = params.get("amount", 0.3)
        
        delay_map = {"small": 800, "medium": 1500, "large": 2500}
        delay_samples = delay_map.get(room_size, 1500)
        
        samples = self._wav_to_samples(audio_data)
        if not samples:
            return audio_data
        
        n = len(samples)
        processed = samples.copy()
        
        # 简单混响：多次衰减延迟叠加
        decay = amount
        delay = delay_samples
        for _ in range(3):  # 3次反射
            for i in range(n):
                if i + delay < n:
                    processed[i + delay] += int(samples[i] * decay)
            decay *= 0.5
            delay = int(delay * 1.5)
        
        # 防止溢出，归一化
        max_val = max(abs(s) for s in processed) or 1
        if max_val > 32767:
            processed = [int(s * 32767 / max_val) for s in processed]
        
        return self._samples_to_wav(processed)

    # ───────────────────────────────────────────────
    # 工具方法
    # ───────────────────────────────────────────────

    def _wav_to_samples(self, audio_data: bytes) -> List[int]:
        """将wav二进制数据转换为样本列表"""
        try:
            with wave.open(io.BytesIO(audio_data), 'rb') as wf:
                n_frames = wf.getnframes()
                raw = wf.readframes(n_frames)
                fmt = f"{n_frames}h"
                return list(struct.unpack(fmt, raw))
        except Exception:
            return []

    def _samples_to_wav(self, samples: List[int]) -> bytes:
        """将样本列表转换为wav二进制数据"""
        import io
        # 裁剪到有效范围
        samples = [max(-32768, min(32767, s)) for s in samples]
        raw = struct.pack(f"{len(samples)}h", *samples)
        
        buf = io.BytesIO()
        with wave.open(buf, 'wb') as wf:
            wf.setnchannels(self.channels)
            wf.setsampwidth(self.bit_depth // 8)
            wf.setframerate(self.sample_rate)
            wf.writeframes(raw)
        
        return buf.getvalue()

    def _mp3_to_wav(self, mp3_data: bytes) -> bytes:
        """MP3转WAV（需要ffmpeg）"""
        if not self.ffmpeg_available:
            # 没有ffmpeg，返回原数据（后续处理会失败）
            return mp3_data
        
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f_in:
            f_in.write(mp3_data)
            in_path = f_in.name
        
        out_path = in_path.replace(".mp3", ".wav")
        
        try:
            subprocess.run([
                "ffmpeg", "-y", "-i", in_path,
                "-ar", str(self.sample_rate),
                "-ac", str(self.channels),
                "-sample_fmt", "s16",
                out_path
            ], capture_output=True, check=True)
            
            with open(out_path, 'rb') as f:
                return f.read()
        finally:
            os.unlink(in_path)
            if os.path.exists(out_path):
                os.unlink(out_path)

    def merge_audio(self, audio_segments: List[bytes],
                    gap_ms: int = 0) -> bytes:
        """
        合并多个音频片段（用sox或纯Python实现）
        
        Args:
            audio_segments: 音频数据列表
            gap_ms: 片段间间隔（毫秒）
        """
        if not audio_segments:
            return b""
        
        if len(audio_segments) == 1:
            return audio_segments[0]
        
        # 使用sox的concatenate功能
        if self.sox_available and gap_ms == 0:
            return self._sox_concatenate(audio_segments)
        
        # 纯Python实现：拼接样本
        all_samples = []
        gap_samples = int(gap_ms * self.sample_rate / 1000)
        
        for seg in audio_segments:
            samples = self._wav_to_samples(seg)
            all_samples.extend(samples)
            all_samples.extend([0] * gap_samples)
        
        # 去掉末尾多余的静音
        if gap_samples > 0 and all_samples:
            all_samples = all_samples[:-gap_samples]
        
        return self._samples_to_wav(all_samples)

    def _sox_concatenate(self, audio_segments: List[bytes]) -> bytes:
        """使用sox拼接音频"""
        import tempfile
        
        temp_files = []
        try:
            for i, seg in enumerate(audio_segments):
                path = f"/tmp/ddp_seg_{i}.wav"
                with open(path, 'wb') as f:
                    f.write(seg)
                temp_files.append(path)
            
            out_path = "/tmp/ddp_merged.wav"
            
            cmd = ["sox"] + temp_files + [out_path]
            subprocess.run(cmd, capture_output=True, check=True)
            
            with open(out_path, 'rb') as f:
                return f.read()
        finally:
            for p in temp_files:
                if os.path.exists(p):
                    os.unlink(p)
            if os.path.exists(out_path):
                os.unlink(out_path)
