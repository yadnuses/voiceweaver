import { ChevronDown, ChevronRight, Plus, Film, Sparkles, Loader2, Volume2 } from 'lucide-react';
import { useState, useEffect } from 'react';
import { useProjectStore } from '../store/useProjectStore';
import { api } from '../api/client';

function AddCharacterForm({ onAdd, onCancel }: { onAdd: (name: string, desc: string) => void; onCancel: () => void }) {
  const [name, setName] = useState('');
  const [desc, setDesc] = useState('');

  return (
    <div className="p-2.5 rounded-md bg-bg-elevated border border-border-standard space-y-2">
      <input
        type="text"
        value={name}
        onChange={(e) => setName(e.target.value)}
        placeholder="角色名称"
        className="w-full px-2 py-1.5 rounded-md bg-bg-canvas border border-border-subtle text-text-primary text-sm placeholder:text-text-quaternary"
        autoFocus
      />
      <input
        type="text"
        value={desc}
        onChange={(e) => setDesc(e.target.value)}
        placeholder="声音画像描述（可选）"
        className="w-full px-2 py-1.5 rounded-md bg-bg-canvas border border-border-subtle text-text-primary text-sm placeholder:text-text-quaternary"
      />
      <div className="flex gap-1.5">
        <button
          onClick={() => { onAdd(name, desc); }}
          disabled={!name.trim()}
          className="flex-1 px-2 py-1 rounded-md bg-accent-bg text-white text-xs hover:bg-accent-hover transition-colors disabled:opacity-50"
        >
          添加
        </button>
        <button
          onClick={onCancel}
          className="px-2 py-1 rounded-md bg-bg-hover text-text-secondary text-xs hover:text-text-primary transition-colors"
        >
          取消
        </button>
      </div>
    </div>
  );
}

function AddSceneForm({ onAdd, onCancel }: { onAdd: (setting: string) => void; onCancel: () => void }) {
  const [setting, setSetting] = useState('');

  return (
    <div className="p-2.5 rounded-md bg-bg-elevated border border-border-standard space-y-2">
      <input
        type="text"
        value={setting}
        onChange={(e) => setSetting(e.target.value)}
        placeholder="场景名称（如：雨夜站台）"
        className="w-full px-2 py-1.5 rounded-md bg-bg-canvas border border-border-subtle text-text-primary text-sm placeholder:text-text-quaternary"
        autoFocus
      />
      <div className="flex gap-1.5">
        <button
          onClick={() => { onAdd(setting); }}
          disabled={!setting.trim()}
          className="flex-1 px-2 py-1 rounded-md bg-accent-bg text-white text-xs hover:bg-accent-hover transition-colors disabled:opacity-50"
        >
          添加
        </button>
        <button
          onClick={onCancel}
          className="px-2 py-1 rounded-md bg-bg-hover text-text-secondary text-xs hover:text-text-primary transition-colors"
        >
          取消
        </button>
      </div>
    </div>
  );
}

function VoiceBadge({ voiceId, voiceMatchedBy }: { voiceId: string; voiceMatchedBy?: string }) {
  const { voices } = useProjectStore();
  const voice = voices.find(v => v.id === voiceId);
  
  return (
    <div className="flex items-center gap-1.5">
      <Volume2 className="w-3 h-3 text-text-quaternary" />
      <span className="text-xs text-text-quaternary">
        {voice ? voice.name : voiceId}
      </span>
      {voiceMatchedBy === 'auto' && (
        <span className="text-[10px] px-1 py-0.5 rounded bg-accent-bg/10 text-accent border border-accent/20">
          AI匹配
        </span>
      )}
    </div>
  );
}

export default function LeftPanel() {
  const { project, selectedSceneId, setSelectedScene, loadDemo, addCharacter, addScene, isLoading, voices, fetchVoices } = useProjectStore();
  const [charsOpen, setCharsOpen] = useState(true);
  const [scenesOpen, setScenesOpen] = useState(true);
  const [showAddChar, setShowAddChar] = useState(false);
  const [showAddScene, setShowAddScene] = useState(false);

  useEffect(() => {
    if (voices.length === 0) {
      fetchVoices();
    }
  }, [voices.length, fetchVoices]);

  const isEmpty = !project;

  return (
    <aside className="w-60 flex flex-col border-r border-border-solid bg-bg-panel shrink-0 overflow-y-auto">
      {isEmpty && (
        <div className="flex-1 flex flex-col items-center justify-center px-4 py-8">
          <div className="relative inline-flex items-center justify-center w-12 h-12 mb-4">
            <div className="absolute inset-0 rounded-xl bg-accent/5 border border-accent/10" />
            <Sparkles className="w-5 h-5 text-accent/40" />
          </div>
          <p className="text-sm text-text-tertiary text-center mb-4">
            还没有项目内容
          </p>
          <button
            onClick={loadDemo}
            disabled={isLoading}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs bg-bg-elevated border border-border-standard text-text-secondary hover:bg-bg-hover hover:text-text-primary transition-colors disabled:opacity-50"
          >
            {isLoading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Sparkles className="w-3.5 h-3.5" />}
            加载示例剧本
          </button>
        </div>
      )}

      {!isEmpty && (
        <>
          {/* Characters Section */}
          <div className="px-3 pt-3">
            <button
              onClick={() => setCharsOpen(!charsOpen)}
              className="flex items-center gap-1.5 w-full text-left mb-2"
            >
              {charsOpen ? <ChevronDown className="w-3.5 h-3.5 text-text-tertiary" /> : <ChevronRight className="w-3.5 h-3.5 text-text-tertiary" />}
              <span className="text-sm font-medium text-text-primary">角色</span>
              <span className="text-xs text-text-quaternary ml-auto">{project.characters.length}</span>
            </button>

            {charsOpen && (
              <div className="space-y-1.5 mb-4">
                {project.characters.length === 0 ? (
                  <div className="px-2 py-3 rounded-md border border-dashed border-border-subtle text-center">
                    <p className="text-xs text-text-quaternary mb-2">还没有角色</p>
                  </div>
                ) : (
                  project.characters.map(char => (
                    <div
                      key={char.id}
                      className="p-2.5 rounded-md bg-bg-elevated border border-border-subtle hover:border-border-standard transition-colors"
                    >
                      <div className="flex items-center gap-2">
                        <span className="w-2.5 h-2.5 rounded-full shrink-0" style={{ backgroundColor: char.color }} />
                        <span className="text-sm font-medium text-text-primary">{char.name}</span>
                      </div>
                      <p className="text-xs text-text-tertiary mt-1 ml-4.5 leading-relaxed">{char.description}</p>
                      <div className="flex items-center justify-between mt-1.5 ml-4.5">
                        <VoiceBadge voiceId={char.voiceId} voiceMatchedBy={char.voiceMatchedBy} />
                        {char.voiceId && (
                          <button
                            onClick={(e) => {
                              e.stopPropagation();
                              const audio = new Audio(api.previewVoice(char.voiceId));
                              audio.play();
                            }}
                            className="flex items-center gap-1 px-1.5 py-0.5 rounded text-[10px] text-text-quaternary hover:text-accent hover:bg-accent-bg/10 transition-colors"
                          >
                            <Volume2 className="w-3 h-3" />
                            试听
                          </button>
                        )}
                      </div>
                    </div>
                  ))
                )}

                {showAddChar ? (
                  <AddCharacterForm
                    onAdd={(name, desc) => { addCharacter(name, desc); setShowAddChar(false); }}
                    onCancel={() => setShowAddChar(false)}
                  />
                ) : (
                  <button
                    onClick={() => setShowAddChar(true)}
                    className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-md text-xs text-text-tertiary hover:text-text-secondary hover:bg-bg-hover transition-colors w-full"
                  >
                    <Plus className="w-3.5 h-3.5" />
                    添加角色
                  </button>
                )}
              </div>
            )}
          </div>

          {/* Scenes Section */}
          <div className="px-3">
            <button
              onClick={() => setScenesOpen(!scenesOpen)}
              className="flex items-center gap-1.5 w-full text-left mb-2"
            >
              {scenesOpen ? <ChevronDown className="w-3.5 h-3.5 text-text-tertiary" /> : <ChevronRight className="w-3.5 h-3.5 text-text-tertiary" />}
              <span className="text-sm font-medium text-text-primary">场景</span>
              <span className="text-xs text-text-quaternary ml-auto">{project.scenes.length}</span>
            </button>

            {scenesOpen && (
              <div className="space-y-0.5">
                {project.scenes.length === 0 ? (
                  <div className="px-2 py-3 rounded-md border border-dashed border-border-subtle text-center">
                    <p className="text-xs text-text-quaternary mb-2">还没有场景</p>
                  </div>
                ) : (
                  project.scenes.map(scene => {
                    const doneCount = scene.lines.filter(l => l.status === 'done').length;
                    const isSelected = scene.id === selectedSceneId;
                    return (
                      <button
                        key={scene.id}
                        onClick={() => setSelectedScene(scene.id)}
                        className={`flex items-center gap-2 w-full px-2.5 py-2 rounded-md text-left transition-colors ${
                          isSelected ? 'bg-accent-bg/10 border-l-2 border-accent' : 'hover:bg-bg-hover border-l-2 border-transparent'
                        }`}
                      >
                        <Film className="w-3.5 h-3.5 text-text-tertiary shrink-0" />
                        <div className="flex-1 min-w-0">
                          <div className="text-xs font-medium text-text-primary truncate">{scene.setting}</div>
                          <div className="text-xs text-text-quaternary">{scene.lines.length}句台词</div>
                        </div>
                        <span className="text-xs text-text-quaternary shrink-0">{doneCount}/{scene.lines.length}</span>
                      </button>
                    );
                  })
                )}

                {showAddScene ? (
                  <AddSceneForm
                    onAdd={(setting) => { addScene(setting); setShowAddScene(false); }}
                    onCancel={() => setShowAddScene(false)}
                  />
                ) : (
                  <button
                    onClick={() => setShowAddScene(true)}
                    className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-md text-xs text-text-tertiary hover:text-text-secondary hover:bg-bg-hover transition-colors w-full"
                  >
                    <Plus className="w-3.5 h-3.5" />
                    添加场景
                  </button>
                )}
              </div>
            )}
          </div>
        </>
      )}
    </aside>
  );
}
