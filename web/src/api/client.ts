const API_BASE = 'http://127.0.0.1:8000/api';

async function fetchJson(path: string, options?: RequestInit) {
  const resp = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  });
  if (!resp.ok) {
    const err = await resp.text();
    throw new Error(err);
  }
  return resp.json();
}

export const api = {
  health: () => fetchJson('/health'),

  getProject: () => fetchJson('/project'),
  createProject: (data: { title: string; specialRequirements?: string }) =>
    fetchJson('/project', { method: 'POST', body: JSON.stringify(data) }),

  addCharacter: (data: { name: string; voiceId?: string; description?: string; color?: string }) =>
    fetchJson('/project/character', { method: 'POST', body: JSON.stringify(data) }),

  addScene: (data: { setting: string; atmosphere?: string }) =>
    fetchJson('/project/scene', { method: 'POST', body: JSON.stringify(data) }),

  addLine: (data: { sceneId: string; characterId: string; text: string; stageDirection?: string; pauseAfterSec?: number }) =>
    fetchJson('/project/line', { method: 'POST', body: JSON.stringify(data) }),

  aiParse: (sceneId?: string) => fetchJson('/ai/parse', { method: 'POST', body: JSON.stringify(sceneId ? { scene_id: sceneId } : {}) }),

  synthesize: (data: { text: string; instruction?: string; voiceId?: string; speed?: number; effects?: any[] }) =>
    fetchJson('/tts/synthesize', { method: 'POST', body: JSON.stringify(data) }),

  getAudioUrl: (taskId: string) => `${API_BASE}/audio/${taskId}`,

  export: () => fetchJson('/export', { method: 'POST', body: '{}' }),

  // 音色库API
  listVoices: () => fetchJson('/voices'),
  matchVoice: (description: string, top_k?: number) =>
    fetchJson('/voices/match', { method: 'POST', body: JSON.stringify({ description, top_k }) }),
  previewVoice: (voiceId: string) => `${API_BASE}/voices/${voiceId}/preview`,

  uploadScript: async (file: File) => {
    const form = new FormData();
    form.append('file', file);
    const resp = await fetch(`${API_BASE}/script/upload`, {
      method: 'POST',
      body: form,
    });
    if (!resp.ok) {
      const err = await resp.text();
      throw new Error(err);
    }
    return resp.json();
  },

  parseScriptFromText: (data: { text: string; title?: string }) =>
    fetchJson('/script/parse-from-text', { method: 'POST', body: JSON.stringify(data) }),
};
