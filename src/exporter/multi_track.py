"""
多轨导出器 —— 生成可导入DAW的工程文件

职责:
- 将Timeline导出为多轨音频文件（每轨独立wav）
- 生成时间轴标记文件（JSON + 可选的DAW格式）
- 可选混音为总输出
- 生成项目元数据

设计原则:
- B + C输出: 多轨音频 + 时间轴标记
- 标记文件包含足够元数据供二次编辑
- 支持常见的DAW导入格式（REAPER的CSV、Audition的XML等）
"""

import json
import os
from typing import Dict, List, Optional
from pathlib import Path

from ..models.schemas import Timeline, Track, AudioClip, TimelineMarker, ProjectOutput
from ..engine.post_processor import PostProcessor


class MultiTrackExporter:
    """多轨导出器"""

    def __init__(self, output_dir: str, sample_rate: int = 24000):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.sample_rate = sample_rate
        self.post_processor = PostProcessor(sample_rate)

    def export(self, timeline: Timeline,
               audio_data_map: Dict[str, bytes],  # clip_id -> audio_bytes
               project_title: str,
               mix_down: bool = False) -> ProjectOutput:
        """
        导出完整项目
        
        Args:
            timeline: 时间轴对象
            audio_data_map: 已生成的音频数据 {clip_id: bytes}
            project_title: 项目标题
            mix_down: 是否生成混音总输出
        
        Returns:
            ProjectOutput: 包含所有导出文件路径
        """
        output = ProjectOutput(project_title=project_title)
        output.timeline = timeline
        
        # 1. 导出各音轨
        for track in timeline.tracks:
            if track.track_type in ("dialog", "narration", "sfx", "bgm"):
                track_file = self._export_track(track, audio_data_map)
                if track_file:
                    output.track_files[track.track_id] = track_file
        
        # 2. 导出时间轴标记
        marker_file = self._export_markers(timeline, project_title)
        output.marker_file = marker_file
        
        # 3. 导出项目元数据
        meta_file = self._export_metadata(timeline, project_title, output.track_files)
        output.metadata_file = meta_file
        
        # 4. 可选混音
        if mix_down:
            mixed = self._mix_down(timeline, audio_data_map)
            if mixed:
                mix_path = self.output_dir / f"{project_title}_混音.wav"
                with open(mix_path, 'wb') as f:
                    f.write(mixed)
                output.mixed_file = str(mix_path)
        
        return output

    def _export_track(self, track: Track,
                      audio_data_map: Dict[str, bytes]) -> Optional[str]:
        """
        导出单个音轨为wav文件
        将轨道上所有clip按时间轴位置拼接
        """
        if not track.clips:
            return None
        
        # 按开始时间排序
        sorted_clips = sorted(track.clips, key=lambda c: c.start_time)
        
        # 构建完整轨道的样本数据
        # 先计算轨道总长度
        if not sorted_clips:
            return None
        
        last_clip = sorted_clips[-1]
        total_duration = last_clip.start_time + last_clip.duration
        total_samples = int(total_duration * self.sample_rate)
        
        # 初始化静音轨道
        import array
        track_samples = array.array('h', [0] * total_samples)
        
        for clip in sorted_clips:
            clip_data = audio_data_map.get(clip.clip_id)
            if not clip_data:
                continue
            
            # 如果是音效/BGM文件路径
            if clip.source_file and os.path.exists(clip.source_file):
                with open(clip.source_file, 'rb') as f:
                    clip_data = f.read()
            
            # 转换为样本
            samples = self.post_processor._wav_to_samples(clip_data)
            if not samples:
                continue
            
            # 计算插入位置
            start_sample = int(clip.start_time * self.sample_rate)
            
            # 混音（叠加到轨道上）
            for i, s in enumerate(samples):
                pos = start_sample + i
                if pos < len(track_samples):
                    # 简单混音（防止溢出）
                    mixed = track_samples[pos] + s
                    track_samples[pos] = max(-32768, min(32767, mixed))
        
        # 导出为wav
        track_file = self.output_dir / f"{track.track_id}.wav"
        wav_data = self.post_processor._samples_to_wav(track_samples.tolist())
        with open(track_file, 'wb') as f:
            f.write(wav_data)
        
        return str(track_file)

    def _export_markers(self, timeline: Timeline, project_title: str) -> str:
        """导出时间轴标记文件"""
        
        # 1. JSON格式（完整元数据）
        json_file = self.output_dir / f"{project_title}_markers.json"
        
        marker_data = {
            "version": "1.0",
            "project": project_title,
            "total_duration": timeline.total_duration,
            "sample_rate": timeline.sample_rate,
            "tracks": [
                {
                    "track_id": t.track_id,
                    "type": t.track_type,
                    "character": t.character,
                    "clips": [
                        {
                            "clip_id": c.clip_id,
                            "start_time": round(c.start_time, 3),
                            "duration": round(c.duration, 3),
                            "text": c.text,
                            "character": c.character,
                            "effects": [
                                {
                                    "type": e.effect_type.value,
                                    "params": e.params
                                } for e in c.effects_applied
                            ]
                        } for c in t.clips
                    ]
                } for t in timeline.tracks
            ],
            "markers": [
                {
                    "time": round(m.time, 3),
                    "label": m.label,
                    "color": m.color,
                    "category": m.category
                } for m in timeline.markers
            ]
        }
        
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(marker_data, f, ensure_ascii=False, indent=2)
        
        # 2. REAPER CSV格式（可直接导入REAPER）
        csv_file = self.output_dir / f"{project_title}_reaper.csv"
        with open(csv_file, 'w', encoding='utf-8') as f:
            f.write("#Name,Time,Color\n")
            for m in timeline.markers:
                f.write(f"{m.label},{m.time},{m.color}\n")
        
        # 3. Audition XML格式（简化版）
        xml_file = self.output_dir / f"{project_title}_audition.xml"
        with open(xml_file, 'w', encoding='utf-8') as f:
            f.write('<?xml version="1.0" encoding="UTF-8"?>\n')
            f.write('<xmeml version="5">\n')
            f.write('  <sequence>\n')
            f.write(f'    <name>{project_title}</name>\n')
            f.write('    <media>\n')
            f.write('      <audio>\n')
            f.write('        <track>\n')
            for t in timeline.tracks:
                for c in t.clips:
                    f.write('          <clipitem>\n')
                    f.write(f'            <name>{c.clip_id}</name>\n')
                    f.write(f'            <start>{int(c.start_time * self.sample_rate)}</start>\n')
                    f.write(f'            <end>{int((c.start_time + c.duration) * self.sample_rate)}</end>\n')
                    f.write(f'            <in>0</in>\n')
                    f.write(f'            <out>{int(c.duration * self.sample_rate)}</out>\n')
                    f.write('          </clipitem>\n')
            f.write('        </track>\n')
            f.write('      </audio>\n')
            f.write('    </media>\n')
            f.write('  </sequence>\n')
            f.write('</xmeml>\n')
        
        return str(json_file)

    def _export_metadata(self, timeline: Timeline, project_title: str,
                         track_files: Dict[str, str]) -> str:
        """导出项目元数据"""
        meta_file = self.output_dir / f"{project_title}_project.json"
        
        metadata = {
            "project": project_title,
            "version": "1.0",
            "exported_at": self._now_iso(),
            "total_duration": round(timeline.total_duration, 3),
            "track_count": len(timeline.tracks),
            "tracks": track_files,
            "markers_count": len(timeline.markers)
        }
        
        with open(meta_file, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, ensure_ascii=False, indent=2)
        
        return str(meta_file)

    def _mix_down(self, timeline: Timeline,
                  audio_data_map: Dict[str, bytes]) -> Optional[bytes]:
        """
        混音为总输出
        将所有音轨叠加为一个立体声文件
        """
        if not timeline.tracks:
            return None
        
        # 找到最长轨道的长度
        total_samples = int(timeline.total_duration * self.sample_rate)
        if total_samples == 0:
            return None
        
        import array
        # 立体声混音
        left_samples = array.array('h', [0] * total_samples)
        right_samples = array.array('h', [0] * total_samples)
        
        for track in timeline.tracks:
            for clip in track.clips:
                clip_data = audio_data_map.get(clip.clip_id)
                if not clip_data:
                    continue
                
                samples = self.post_processor._wav_to_samples(clip_data)
                if not samples:
                    continue
                
                start_sample = int(clip.start_time * self.sample_rate)
                
                # 简单混音
                for i, s in enumerate(samples):
                    pos = start_sample + i
                    if pos < total_samples:
                        # BGM和音效放小声
                        if track.track_type in ("bgm", "sfx"):
                            s = int(s * 0.3)
                        
                        mixed_l = left_samples[pos] + s
                        mixed_r = right_samples[pos] + s
                        left_samples[pos] = max(-32768, min(32767, mixed_l))
                        right_samples[pos] = max(-32768, min(32767, mixed_r))
        
        # 导出为立体声wav
        import struct, io, wave
        
        # 交错左右声道
        interleaved = []
        for l, r in zip(left_samples, right_samples):
            interleaved.append(l)
            interleaved.append(r)
        
        raw = struct.pack(f"{len(interleaved)}h", *interleaved)
        
        buf = io.BytesIO()
        with wave.open(buf, 'wb') as wf:
            wf.setnchannels(2)  # stereo
            wf.setsampwidth(2)  # 16bit
            wf.setframerate(self.sample_rate)
            wf.writeframes(raw)
        
        return buf.getvalue()

    @staticmethod
    def _now_iso() -> str:
        """当前ISO格式时间"""
        from datetime import datetime
        return datetime.now().isoformat()
