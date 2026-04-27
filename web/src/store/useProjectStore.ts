import { create } from 'zustand';
import type { Project, Track, Line, VoiceEntry } from '../types';
import { api } from '../api/client';

const CHARACTER_COLORS = [
  '#7170ff', '#5e6ad2', '#7a7fad', '#828fff',
  '#27a644', '#10b981', '#0ea5e9', '#f59e0b',
  '#ef4444', '#ec4899', '#8b5cf6', '#14b8a6',
];

function buildTracks(project: Project): Track[] {
  const tracks: Track[] = [];
  let currentTime = 0;

  project.characters.forEach(char => {
    const clips: any[] = [];
    project.scenes.forEach(scene => {
      scene.lines
        .filter(l => l.characterId === char.id && !l.isNarration)
        .forEach(line => {
          const d = line.duration || 2.0;
          clips.push({
            id: `clip-${line.id}`, lineId: line.id, characterId: char.id,
            text: line.text, startTime: currentTime, duration: d,
            color: char.color, effects: line.effects || [],
          });
          currentTime += d + (line.pauseAfterSec || 0.3);
        });
      currentTime += 1.0;
    });
    if (clips.length > 0) {
      tracks.push({
        id: `dialog-${char.id}`, name: char.name, type: 'dialog',
        characterId: char.id, clips, visible: true, muted: false,
      });
    }
  });

  if (tracks.length > 0) {
    tracks.push({
      id: 'sfx', name: '音效', type: 'sfx',
      clips: [{ id: 'clip-sfx-1', lineId: '', characterId: '', text: '环境音', startTime: 0, duration: Math.ceil(currentTime + 2), color: '#f59e0b', effects: [] }],
      visible: true, muted: false,
    });
  }

  return tracks;
}

interface ProjectState {
  project: Project | null;
  tracks: Track[];
  totalDuration: number;
  selectedLineId: string | null;
  selectedSceneId: string;
  isPlaying: boolean;
  currentTime: number;
  engineStatus: 'ready' | 'connecting' | 'error';
  apiQuota: number;
  isLoading: boolean;
  error: string | null;
  voices: VoiceEntry[];

  // Actions
  setSelectedLine: (id: string | null) => void;
  setSelectedScene: (id: string) => void;
  togglePlay: () => void;
  setCurrentTime: (t: number) => void;
  clearError: () => void;

  // API actions
  fetchProject: () => Promise<void>;
  createProject: (title: string) => Promise<void>;
  addCharacter: (name: string, description?: string) => Promise<void>;
  addScene: (setting: string) => Promise<void>;
  addLine: (sceneId: string, characterId: string, text: string, stageDirection?: string) => Promise<void>;
  aiParse: (sceneId?: string) => Promise<void>;
  synthesizeLine: (line: Line) => Promise<string | null>;
  loadDemo: () => void;
  uploadAndParse: (file: File) => Promise<void>;
  fetchVoices: () => Promise<void>;
  matchVoiceForCharacter: (characterId: string, description: string) => Promise<void>;
  setCharacterVoice: (characterId: string, voiceId: string) => void;
}

export const useProjectStore = create<ProjectState>((set, get) => ({
  project: null,
  tracks: [],
  totalDuration: 0,
  selectedLineId: null,
  selectedSceneId: '',
  isPlaying: false,
  currentTime: 0,
  engineStatus: 'ready',
  apiQuota: 9847,
  isLoading: false,
  error: null,
  voices: [],

  setSelectedLine: (id) => set({ selectedLineId: id }),
  setSelectedScene: (id) => set({ selectedSceneId: id }),
  togglePlay: () => set(s => ({ isPlaying: !s.isPlaying })),
  setCurrentTime: (t) => set({ currentTime: t }),
  clearError: () => set({ error: null }),

  fetchProject: async () => {
    try {
      const data = await api.getProject();
      const project = data.project as Project | null;
      set({
        project,
        tracks: project ? buildTracks(project) : [],
        totalDuration: project ? Math.ceil(project.scenes.reduce((sum, s) => sum + s.lines.reduce((ls, l) => ls + (l.duration || 2) + (l.pauseAfterSec || 0.3), 0) + 1, 0) + 2) : 0,
        selectedSceneId: project && project.scenes.length > 0 ? project.scenes[0].id : '',
      });
    } catch (e: any) {
      set({ error: e.message });
    }
  },

  createProject: async (title) => {
    set({ isLoading: true, error: null });
    try {
      await api.createProject({ title });
      await get().fetchProject();
    } catch (e: any) {
      set({ error: e.message });
    } finally {
      set({ isLoading: false });
    }
  },

  addCharacter: async (name, description = '') => {
    set({ isLoading: true, error: null });
    try {
      const color = CHARACTER_COLORS[(get().project?.characters.length || 0) % CHARACTER_COLORS.length];
      await api.addCharacter({ name, description, color });
      await get().fetchProject();
    } catch (e: any) {
      set({ error: e.message });
    } finally {
      set({ isLoading: false });
    }
  },

  addScene: async (setting) => {
    set({ isLoading: true, error: null });
    try {
      await api.addScene({ setting });
      await get().fetchProject();
    } catch (e: any) {
      set({ error: e.message });
    } finally {
      set({ isLoading: false });
    }
  },

  addLine: async (sceneId, characterId, text, stageDirection = '') => {
    set({ isLoading: true, error: null });
    try {
      await api.addLine({ sceneId, characterId, text, stageDirection });
      await get().fetchProject();
    } catch (e: any) {
      set({ error: e.message });
    } finally {
      set({ isLoading: false });
    }
  },

  aiParse: async (sceneId?: string) => {
    set({ isLoading: true, error: null });
    try {
      await api.aiParse(sceneId);
      await get().fetchProject();
    } catch (e: any) {
      set({ error: e.message });
    } finally {
      set({ isLoading: false });
    }
  },

  synthesizeLine: async (line) => {
    try {
      const project = get().project;
      const character = project?.characters.find(c => c.id === line.characterId);
      const result = await api.synthesize({
        text: line.text,
        instruction: line.instruction || '',
        voiceId: character?.voiceId || 'default',
        speed: line.speedRatio || 1.0,
        effects: line.effects || [],
      });
      if (result.success) {
        return api.getAudioUrl(result.task_id);
      }
      set({ error: result.error || 'TTS合成失败' });
      return null;
    } catch (e: any) {
      set({ error: e.message });
      return null;
    }
  },

  loadDemo: () => {
    const demoProject: Project = {
      id: 'demo-1',
      title: '雨夜',
      specialRequirements: '整体基调压抑克制，女主角的情绪需要层层递进',
      characters: [
        {
          id: 'char-1',
          name: '林晓',
          voiceId: 'zhichu',
          description: '25岁女性，温柔但倔强，声音清亮但此刻压抑',
          color: CHARACTER_COLORS[0],
          voiceMatchedBy: 'auto',
        },
      ],
      scenes: [
        {
          id: 'scene-1',
          setting: '雨夜站台',
          atmosphere: '压抑、潮湿、离别',
          lines: [
            {
              id: 'line-1', characterId: 'char-1', text: '我没事。',
              stageDirection: '平静但克制，语速正常',
              isNarration: false, overlapWithPrev: false, interruptPrev: false,
              pauseAfterSec: 0.5, status: 'done',
              instruction: '平静的语气，轻微压抑', speedRatio: 1.0, effects: [], duration: 1.8,
            },
            {
              id: 'line-2', characterId: 'char-1', text: '真的没事。',
              stageDirection: '重复强调，声音微颤，语速放慢',
              isNarration: false, overlapWithPrev: false, interruptPrev: false,
              pauseAfterSec: 0.8, status: 'done',
              instruction: '压抑的悲伤，尾音微微颤抖，语速放慢', speedRatio: 0.85, effects: [], duration: 2.4,
            },
            {
              id: 'line-3', characterId: 'char-1', text: '你走吧。',
              stageDirection: '压低声音，短促',
              isNarration: false, overlapWithPrev: false, interruptPrev: false,
              pauseAfterSec: 1.0, status: 'done',
              instruction: '压低声音，短促有力，压抑', speedRatio: 0.8, effects: [], duration: 1.5,
            },
            {
              id: 'line-4', characterId: 'char-1', text: '别回头。',
              stageDirection: '声音更低，近乎耳语，带压抑的颤抖',
              isNarration: false, overlapWithPrev: false, interruptPrev: false,
              pauseAfterSec: 0.5, status: 'synthesizing',
              instruction: '近乎耳语，压抑的颤抖', speedRatio: 0.7, effects: [], duration: 2.0,
            },
            {
              id: 'line-5', characterId: 'char-1', text: '求你了。',
              stageDirection: '情绪崩溃，哽咽，尾音颤抖，停顿2秒',
              isNarration: false, overlapWithPrev: false, interruptPrev: false,
              pauseAfterSec: 2.0, status: 'pending',
              effects: [
                { type: 'silence_insert', params: { duration: 2.0, position: 'after' }, label: '静音插入 2.0s' },
                { type: 'breath_overlay', params: { intensity: 'heavy', position: 'before' }, label: '气息叠加 heavy' },
              ],
            },
          ],
        },
      ],
    };

    set({
      project: demoProject,
      tracks: buildTracks(demoProject),
      totalDuration: 15,
      selectedLineId: 'line-1',
      selectedSceneId: 'scene-1',
    });
  },

  uploadAndParse: async (file: File) => {
    set({ isLoading: true, error: null });
    try {
      // 1. 上传文件获取文本
      const uploadResult = await api.uploadScript(file);
      if (!uploadResult.success) throw new Error('文件上传失败');
      
      // 2. 调用AI解析
      const parseResult = await api.parseScriptFromText({
        text: uploadResult.text,
        title: file.name.replace(/\.[^/.]+$/, ''),
      });
      if (!parseResult.success) throw new Error('剧本解析失败');
      
      // 3. 将解析结果转换为Project格式
      const raw = parseResult.project;
      const project: Project = {
        id: raw.id || 'project-auto',
        title: raw.title || '未命名项目',
        specialRequirements: raw.specialRequirements || '',
        characters: (raw.characters || []).map((c: any, i: number) => ({
          id: c.id || `char-${i+1}`,
          name: c.name || '未命名角色',
          voiceId: c.voiceId || 'alloy',
          description: c.description || '',
          color: c.color || CHARACTER_COLORS[i % CHARACTER_COLORS.length],
        })),
        scenes: (raw.scenes || []).map((s: any, si: number) => ({
          id: s.id || `scene-${si+1}`,
          setting: s.setting || '新场景',
          atmosphere: s.atmosphere || '',
          lines: (s.lines || []).map((l: any, li: number) => ({
            id: l.id || `line-${si+1}-${li+1}`,
            characterId: l.characterId || (raw.characters?.[0]?.id || 'char-1'),
            text: l.text || '',
            stageDirection: l.stageDirection || '',
            isNarration: l.isNarration || false,
            overlapWithPrev: false,
            interruptPrev: false,
            pauseAfterSec: l.pauseAfterSec ?? 0.5,
            status: 'pending' as const,
            instruction: l.instruction || '',
            speedRatio: l.speedRatio || 1.0,
            effects: l.effects || [],
            duration: l.duration || 2.0,
          })),
        })),
      };
      
      // 4. 自动为角色匹配音色
      if (project.characters.length > 0) {
        for (const char of project.characters) {
          if (char.description && !char.voiceId) {
            try {
              const matchResult = await api.matchVoice(char.description, 1);
              if (matchResult.success && matchResult.matches.length > 0) {
                const best = matchResult.matches[0];
                char.voiceId = best.voice_id;
                char.voiceMatchedBy = 'auto';
              }
            } catch {
              // 匹配失败不影响整体流程
            }
          }
        }
      }
      
      set({
        project,
        tracks: buildTracks(project),
        totalDuration: project ? Math.ceil(project.scenes.reduce((sum, s) => sum + s.lines.reduce((ls, l) => ls + (l.duration || 2) + (l.pauseAfterSec || 0.3), 0) + 1, 0) + 2) : 0,
        selectedSceneId: project.scenes.length > 0 ? project.scenes[0].id : '',
        selectedLineId: null,
      });
    } catch (e: any) {
      set({ error: e.message });
    } finally {
      set({ isLoading: false });
    }
  },

  fetchVoices: async () => {
    try {
      const result = await api.listVoices();
      if (result.success) {
        set({ voices: result.voices });
      }
    } catch (e: any) {
      set({ error: e.message });
    }
  },

  matchVoiceForCharacter: async (characterId: string, description: string) => {
    set({ isLoading: true, error: null });
    try {
      const result = await api.matchVoice(description, 3);
      if (result.success && result.matches.length > 0) {
        const best = result.matches[0];
        const project = get().project;
        if (project) {
          const char = project.characters.find(c => c.id === characterId);
          if (char) {
            char.voiceId = best.voice_id;
            char.voiceMatchedBy = 'auto';
            set({ project: { ...project } });
          }
        }
      }
    } catch (e: any) {
      set({ error: e.message });
    } finally {
      set({ isLoading: false });
    }
  },

  setCharacterVoice: (characterId: string, voiceId: string) => {
    const project = get().project;
    if (!project) return;
    const char = project.characters.find(c => c.id === characterId);
    if (char) {
      char.voiceId = voiceId;
      char.voiceMatchedBy = 'manual';
      set({ project: { ...project } });
    }
  },
}));
