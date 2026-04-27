export interface Character {
  id: string;
  name: string;
  voiceId: string;
  description: string;
  color: string;
  voiceMatchedBy?: string;  // "auto" | "manual" | "preset"
}

export interface VoiceEntry {
  id: string;
  name: string;
  gender: 'male' | 'female' | 'neutral';
  age_group: string;
  personality: string[];
  voice_quality: string[];
  description: string;
  engine_params: Record<string, unknown>;
}

export interface Line {
  id: string;
  characterId: string;
  text: string;
  stageDirection: string;
  isNarration: boolean;
  overlapWithPrev: boolean;
  interruptPrev: boolean;
  pauseAfterSec: number | null;
  // AI解析后填充
  instruction?: string;
  speedRatio?: number;
  effects?: PostEffect[];
  status: 'pending' | 'synthesizing' | 'done' | 'error';
  audioUrl?: string;
  duration?: number;
  // 时间轴手动偏移（秒）
  manualOffset?: number;
}

export interface PostEffect {
  type: 'silence_insert' | 'volume_envelope' | 'breath_overlay' | 'tremble' | 'fade_in' | 'fade_out' | 'reverb';
  params: Record<string, unknown>;
  label: string;
}

export interface Scene {
  id: string;
  setting: string;
  atmosphere: string;
  lines: Line[];
}

export interface Project {
  id: string;
  title: string;
  characters: Character[];
  scenes: Scene[];
  specialRequirements: string;
}

export interface TimelineClip {
  id: string;
  lineId: string;
  characterId: string;
  text: string;
  startTime: number;
  duration: number;
  color: string;
  effects: PostEffect[];
}

export interface Track {
  id: string;
  name: string;
  type: 'dialog' | 'narration' | 'sfx' | 'bgm';
  characterId?: string;
  clips: TimelineClip[];
  visible: boolean;
  muted: boolean;
}
