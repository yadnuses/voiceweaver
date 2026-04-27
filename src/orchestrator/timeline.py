"""
时序协调器 —— 多角色对话节奏编排引擎

职责:
- 根据台词属性（overlap/interrupt/pause）计算精确时间轴
- 生成多轨结构（每角色一轨 + 音效轨 + 旁白轨）
- 处理对话节奏：正常交替、接话、打断、重叠

设计原则:
- 时间精确到毫秒
- 支持实时预览和最终渲染两种模式
- 预留音效轨和BGM轨的位置
"""

from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, field

from ..models.schemas import (
    StructuredProject, StructuredScene, TTSTask,
    Timeline, Track, AudioClip, TimelineMarker,
    Line
)


@dataclass
class TimingNode:
    """时间轴上的节点（用于计算时序）"""
    task_id: str
    character: str
    text: str
    start_time: float          # 开始时间（秒）
    duration: float            # 预估/实际时长（秒）
    end_time: float            # 结束时间（秒）
    is_narration: bool = False
    overlap_with_prev: bool = False
    interrupt_prev: bool = False
    pause_after_sec: Optional[float] = None


class TimelineOrchestrator:
    """时序协调器"""

    def __init__(self, default_pause: float = 0.3):
        self.default_pause = default_pause  # 默认句间停顿

    def build_timeline(self, project: StructuredProject,
                       actual_durations: Dict[str, float] = None) -> Timeline:
        """
        构建完整时间轴
        
        Args:
            project: 结构化项目
            actual_durations: 实际音频时长 {task_id: duration_sec}
                              如果为空则使用预估时长
        
        Returns:
            Timeline: 完整时间轴对象
        """
        timeline = Timeline()
        tracks_map: Dict[str, Track] = {}  # track_id -> Track
        current_time = 0.0
        
        for scene in project.scenes:
            # 场景开始标记
            timeline.markers.append(TimelineMarker(
                time=current_time,
                label=f"场景: {scene.setting}",
                category="scene"
            ))
            
            # 处理场景中的每一句
            prev_nodes: Dict[str, TimingNode] = {}  # 每个角色的上一句
            
            for i, task in enumerate(scene.tasks):
                # 确定这一句的时间位置
                char = task.character
                is_narration = False  # 从原始Line中获取，但StructuredTask中没有这个字段
                
                # 获取实际/预估时长
                duration = actual_durations.get(task.task_id) if actual_durations else None
                if duration is None:
                    # 从task的estimated_duration或估算
                    duration = max(task.estimated_duration, 1.0)
                
                # 查找这一句是否有特殊时序要求（需要从原始script中找，但这里简化处理）
                # 实际实现中应该在parser阶段保留这些属性
                overlap = False
                interrupt = False
                pause_after = None
                
                # 从effects中推断pause_after
                for ef in task.effects:
                    if ef.effect_type.value == "silence_insert":
                        pause_after = ef.params.get("duration")
                
                # 计算开始时间
                if i == 0:
                    start_time = current_time
                elif overlap:
                    # 接话：与上一句同时开始或稍晚
                    start_time = current_time - duration * 0.3  # 重叠30%
                elif interrupt:
                    # 打断：在上一句中间插入
                    start_time = current_time - duration * 0.5
                else:
                    # 正常交替：上一句结束后 + 停顿
                    start_time = current_time + self.default_pause
                
                start_time = max(start_time, 0)  # 不能为负
                end_time = start_time + duration
                
                # 创建TimingNode
                node = TimingNode(
                    task_id=task.task_id,
                    character=char,
                    text=task.text,
                    start_time=start_time,
                    duration=duration,
                    end_time=end_time,
                    is_narration=is_narration,
                    overlap_with_prev=overlap,
                    interrupt_prev=interrupt,
                    pause_after_sec=pause_after
                )
                
                # 创建或获取音轨
                track_type = "narration" if is_narration else "dialog"
                track_id = f"{track_type}_{char}"
                
                if track_id not in tracks_map:
                    tracks_map[track_id] = Track(
                        track_id=track_id,
                        track_type=track_type,
                        character=char,
                        clips=[]
                    )
                
                # 创建Clip
                clip = AudioClip(
                    clip_id=task.task_id,
                    track_id=track_id,
                    start_time=start_time,
                    duration=duration,
                    text=task.text,
                    character=char,
                    effects_applied=task.effects
                )
                tracks_map[track_id].clips.append(clip)
                
                # 添加时间轴标记
                timeline.markers.append(TimelineMarker(
                    time=start_time,
                    label=f"{char}: {task.text[:15]}...",
                    category="line"
                ))
                
                # 更新时间
                if pause_after:
                    current_time = end_time + pause_after
                else:
                    current_time = end_time
                
                prev_nodes[char] = node
            
            # 场景结束后增加间隔
            current_time += 1.0
        
        # 收集所有音轨
        timeline.tracks = list(tracks_map.values())
        timeline.total_duration = current_time
        
        return timeline

    def calculate_parallel_timing(self, scene_tasks: List[TTSTask],
                                   timing_hints: List[Dict] = None) -> List[Tuple[float, float]]:
        """
        计算并行对话的时间位置
        
        用于处理复杂的对话场景，如多人同时说话、打断等
        
        Args:
            scene_tasks: 场景中的任务列表
            timing_hints: 时序提示 [{"type": "overlap"/"interrupt"/"pause", "target": task_id, "param": ...}]
        
        Returns:
            [(start_time, end_time), ...]
        """
        positions = []
        current = 0.0
        
        hints = timing_hints or []
        hint_map = {h["target"]: h for h in hints}
        
        for task in scene_tasks:
            duration = max(task.estimated_duration, 1.0)
            hint = hint_map.get(task.task_id, {})
            hint_type = hint.get("type", "normal")
            
            if hint_type == "overlap":
                # 与前一句重叠
                overlap_ratio = hint.get("param", 0.3)
                start = current - duration * overlap_ratio
            elif hint_type == "interrupt":
                # 打断前一句
                interrupt_point = hint.get("param", 0.5)
                start = current - duration * interrupt_point
            elif hint_type == "pause":
                # 暂停后接话
                pause = hint.get("param", 0.5)
                start = current + pause
            else:
                # 正常交替
                start = current + self.default_pause
            
            start = max(start, 0)
            end = start + duration
            positions.append((start, end))
            
            # 更新current为所有已放置任务的最远结束点
            current = max(current, end)
        
        return positions

    def add_bgm_track(self, timeline: Timeline,
                      bgm_file: str,
                      start_time: float = 0,
                      end_time: Optional[float] = None,
                      volume: float = 0.3) -> Track:
        """
        添加背景音乐轨
        
        Args:
            timeline: 现有时间轴
            bgm_file: BGM文件路径
            start_time: 开始时间
            end_time: 结束时间（None则到时间轴结束）
            volume: 音量比例
        """
        end = end_time or timeline.total_duration
        
        track = Track(
            track_id="bgm",
            track_type="bgm",
            clips=[AudioClip(
                clip_id="bgm_main",
                track_id="bgm",
                source_file=bgm_file,
                start_time=start_time,
                duration=end - start_time
            )]
        )
        
        timeline.tracks.append(track)
        timeline.markers.append(TimelineMarker(
            time=start_time,
            label=f"BGM开始",
            category="effect"
        ))
        
        return track

    def add_sfx_track(self, timeline: Timeline,
                      sfx_events: List[Dict]) -> Track:
        """
        添加音效轨
        
        Args:
            timeline: 现有时间轴
            sfx_events: [{"file": "rain.wav", "time": 5.0, "duration": 10.0}, ...]
        """
        clips = []
        for i, event in enumerate(sfx_events):
            clips.append(AudioClip(
                clip_id=f"sfx_{i}",
                track_id="sfx",
                source_file=event["file"],
                start_time=event["time"],
                duration=event.get("duration", 1.0)
            ))
            timeline.markers.append(TimelineMarker(
                time=event["time"],
                label=f"音效: {event['file']}",
                category="effect"
            ))
        
        track = Track(
            track_id="sfx",
            track_type="sfx",
            clips=clips
        )
        timeline.tracks.append(track)
        return track
