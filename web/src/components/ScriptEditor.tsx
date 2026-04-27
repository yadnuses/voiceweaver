import { useState, useRef, useCallback } from 'react';
import { RefreshCw, MoreHorizontal, AlertCircle, CheckCircle2, Loader2, Clock, Wand2, Sparkles, Plus, Mic, Upload } from 'lucide-react';
import { useProjectStore } from '../store/useProjectStore';
import type { Line } from '../types';

function StatusBadge({ status }: { status: Line['status'] }) {
  if (status === 'done') return <CheckCircle2 className="w-4 h-4 text-success shrink-0" />;
  if (status === 'synthesizing') return <Loader2 className="w-4 h-4 text-accent animate-spin shrink-0" />;
  if (status === 'error') return <AlertCircle className="w-4 h-4 text-error shrink-0" />;
  return null;
}

function StatusText({ status }: { status: Line['status'] }) {
  const map: Record<string, string> = {
    pending: '待合成',
    synthesizing: '合成中...',
    done: '已合成',
    error: '失败',
  };
  const color: Record<string, string> = {
    pending: 'text-text-quaternary',
    synthesizing: 'text-accent',
    done: 'text-success',
    error: 'text-error',
  };
  return <span className={`text-xs ${color[status]}`}>{map[status]}</span>;
}

function EmptyState() {
  const { loadDemo, uploadAndParse, isLoading } = useProjectStore();
  const [dragOver, setDragOver] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleFile = async (file: File) => {
    const ext = file.name.toLowerCase();
    if (!ext.endsWith('.md') && !ext.endsWith('.docx')) {
      alert('请上传 .md 或 .docx 格式的剧本文件');
      return;
    }
    await uploadAndParse(file);
  };

  const onDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(false);
    const file = e.dataTransfer.files[0];
    if (file) handleFile(file);
  }, []);

  const onDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(true);
  }, []);

  const onDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(false);
  }, []);

  return (
    <div className="flex-1 flex items-center justify-center">
      <div className="text-center max-w-md px-6">
        <div className="relative inline-flex items-center justify-center w-20 h-20 mb-6">
          <div className="absolute inset-0 rounded-2xl bg-accent/5 border border-accent/10" />
          <Sparkles className="w-8 h-8 text-accent/60" />
        </div>

        <h2 className="text-lg font-medium text-text-primary mb-2 tracking-tight">
          开始你的第一个AI广播剧项目
        </h2>
        <p className="text-sm text-text-tertiary mb-8 leading-relaxed">
          上传剧本文件，AI导演自动识别角色、场景和台词
        </p>

        {/* Upload Drop Zone */}
        <div
          onDrop={onDrop}
          onDragOver={onDragOver}
          onDragLeave={onDragLeave}
          onClick={() => fileInputRef.current?.click()}
          className={`
            relative border-2 border-dashed rounded-xl p-8 mb-4 cursor-pointer transition-all
            ${dragOver
              ? 'border-accent bg-accent/5'
              : 'border-border-standard hover:border-border-light hover:bg-bg-elevated'
            }
          `}
        >
          <input
            ref={fileInputRef}
            type="file"
            accept=".md,.docx"
            onChange={(e) => { const f = e.target.files?.[0]; if (f) handleFile(f); }}
            className="hidden"
          />
          <div className="flex flex-col items-center gap-3">
            {isLoading ? (
              <Loader2 className="w-8 h-8 text-accent animate-spin" />
            ) : (
              <Upload className={`w-8 h-8 ${dragOver ? 'text-accent' : 'text-text-tertiary'}`} />
            )}
            <div>
              <p className="text-sm text-text-secondary font-medium">
                {isLoading ? '正在解析剧本...' : '点击或拖拽上传剧本'}
              </p>
              <p className="text-xs text-text-quaternary mt-1">
                支持 .md 和 .docx 格式
              </p>
            </div>
          </div>
        </div>

        <button
          onClick={loadDemo}
          disabled={isLoading}
          className="w-full flex items-center justify-center gap-2 px-4 py-2.5 rounded-lg bg-bg-elevated border border-border-standard text-text-secondary text-sm hover:bg-bg-hover hover:text-text-primary transition-colors disabled:opacity-50"
        >
          {isLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
          加载示例剧本「雨夜」
        </button>

        <div className="mt-8 pt-6 border-t border-border-subtle">
          <p className="text-xs text-text-quaternary leading-relaxed">
            三步完成制作：<br />
            1. 上传剧本（支持 Markdown / Word）<br />
            2. AI自动识别角色、场景、台词<br />
            3. 一键生成多轨音频
          </p>
        </div>
      </div>
    </div>
  );
}

function AddLineForm({ sceneId, characters, onAdd }: { sceneId: string; characters: any[]; onAdd: (sceneId: string, charId: string, text: string, direction: string) => void }) {
  const [show, setShow] = useState(false);
  const [text, setText] = useState('');
  const [direction, setDirection] = useState('');
  const [charId, setCharId] = useState(characters[0]?.id || '');

  if (!show) {
    return (
      <button
        onClick={() => setShow(true)}
        className="w-full py-3 rounded-lg border border-dashed border-border-standard text-text-tertiary hover:text-text-secondary hover:border-border-light transition-colors text-sm"
      >
        + 添加台词
      </button>
    );
  }

  return (
    <div className="p-4 rounded-lg bg-bg-elevated border border-border-standard space-y-3">
      <select
        value={charId}
        onChange={(e) => setCharId(e.target.value)}
        className="w-full px-3 py-2 rounded-md bg-bg-canvas border border-border-subtle text-text-primary text-sm"
      >
        {characters.map(c => (
          <option key={c.id} value={c.id}>{c.name}</option>
        ))}
      </select>
      <input
        type="text"
        value={text}
        onChange={(e) => setText(e.target.value)}
        placeholder="台词文本..."
        className="w-full px-3 py-2 rounded-md bg-bg-canvas border border-border-subtle text-text-primary text-sm placeholder:text-text-quaternary"
        autoFocus
      />
      <input
        type="text"
        value={direction}
        onChange={(e) => setDirection(e.target.value)}
        placeholder="舞台指示（可选）..."
        className="w-full px-3 py-2 rounded-md bg-bg-canvas border border-border-subtle text-text-primary text-sm placeholder:text-text-quaternary"
      />
      <div className="flex gap-2">
        <button
          onClick={() => { onAdd(sceneId, charId, text, direction); setShow(false); setText(''); setDirection(''); }}
          disabled={!text.trim()}
          className="flex-1 px-3 py-1.5 rounded-md bg-accent-bg text-white text-xs hover:bg-accent-hover transition-colors disabled:opacity-50"
        >
          添加
        </button>
        <button
          onClick={() => setShow(false)}
          className="px-3 py-1.5 rounded-md bg-bg-hover text-text-secondary text-xs hover:text-text-primary transition-colors"
        >
          取消
        </button>
      </div>
    </div>
  );
}

export default function ScriptEditor() {
  const { project, selectedSceneId, selectedLineId, setSelectedLine, synthesizeLine, aiParse, isLoading } = useProjectStore();
  const [playingLine, setPlayingLine] = useState<string | null>(null);

  if (!project) {
    return <EmptyState />;
  }

  const scene = project.scenes.find(s => s.id === selectedSceneId);

  if (!scene) {
    return (
      <div className="flex-1 flex items-center justify-center">
        <div className="text-center">
          <p className="text-text-tertiary text-sm mb-4">请选择一个场景</p>
          {project.scenes.length === 0 && (
            <button
              onClick={() => useProjectStore.getState().addScene('新场景')}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs bg-accent-bg text-white hover:bg-accent-hover transition-colors mx-auto"
            >
              <Plus className="w-3.5 h-3.5" />
              创建第一个场景
            </button>
          )}
        </div>
      </div>
    );
  }

  const charMap = new Map(project.characters.map(c => [c.id, c]));

  const handlePlay = async (line: Line) => {
    if (line.status !== 'done' || !line.instruction) {
      // 先合成
      setPlayingLine(line.id);
      const audioUrl = await synthesizeLine(line);
      setPlayingLine(null);
      if (audioUrl) {
        const audio = new Audio(audioUrl);
        audio.play();
      }
    } else {
      // 直接播放（假设已经有音频）
      const audioUrl = await synthesizeLine(line);
      if (audioUrl) {
        const audio = new Audio(audioUrl);
        audio.play();
      }
    }
  };

  return (
    <div className="flex-1 flex flex-col min-w-0">
      {/* Scene Header */}
      <div className="px-5 pt-4 pb-3">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-lg font-medium text-text-primary tracking-tight">{scene.setting}</h2>
            <p className="text-xs text-text-tertiary mt-0.5">氛围: {scene.atmosphere}</p>
          </div>
          <div className="flex items-center gap-2">
            <span className="text-xs text-text-quaternary">当前场景</span>
            <button
              onClick={() => aiParse(scene.id)}
              disabled={isLoading || scene.lines.length === 0}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs bg-accent-bg/20 text-accent hover:bg-accent-bg/30 transition-colors disabled:opacity-50"
            >
              {isLoading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Wand2 className="w-3.5 h-3.5" />}
              解析本场景
            </button>
          </div>
        </div>
      </div>

      {/* Lines */}
      <div className="flex-1 overflow-y-auto px-5 pb-4 space-y-3">
        {scene.lines.map((line) => {
          const char = charMap.get(line.characterId);
          const isSelected = line.id === selectedLineId;
          const isPlayingThis = playingLine === line.id;

          return (
            <div
              key={line.id}
              onClick={() => setSelectedLine(line.id)}
              className={`rounded-lg border transition-all cursor-pointer ${
                isSelected
                  ? 'bg-bg-elevated border-accent/40 ring-1 ring-accent/20'
                  : 'bg-bg-elevated border-border-standard hover:border-border-light'
              }`}
            >
              <div className="p-4">
                {/* Character & Status */}
                <div className="flex items-center justify-between mb-3">
                  <div className="flex items-center gap-2">
                    <span
                      className="w-2.5 h-2.5 rounded-full"
                      style={{ backgroundColor: char?.color || '#8a8f98' }}
                    />
                    <span className="text-sm font-medium text-text-primary">
                      {char?.name || '未知角色'}
                    </span>
                    {line.isNarration && (
                      <span className="text-xs px-1.5 py-0.5 rounded bg-bg-hover text-text-tertiary">旁白</span>
                    )}
                  </div>
                  <div className="flex items-center gap-2">
                    <StatusText status={line.status} />
                    <StatusBadge status={line.status} />
                  </div>
                </div>

                {/* Text */}
                <div className="mb-3">
                  <p className="text-base text-text-primary font-mono">"{line.text}"</p>
                  {line.stageDirection && (
                    <p className="text-xs text-text-tertiary mt-1.5 italic">{line.stageDirection}</p>
                  )}
                </div>

                {/* AI Parsed Result */}
                {line.instruction && (
                  <div className="border-t border-border-subtle pt-3 mt-3">
                    <div className="space-y-2">
                      <div className="flex items-start gap-2">
                        <span className="text-xs text-text-quaternary shrink-0 mt-0.5">AI指令</span>
                        <span className="text-xs text-text-secondary">{line.instruction}</span>
                      </div>
                      {line.speedRatio && line.speedRatio !== 1.0 && (
                        <div className="flex items-center gap-2">
                          <span className="text-xs text-text-quaternary">语速</span>
                          <span className="text-xs text-text-secondary">{line.speedRatio}x</span>
                        </div>
                      )}
                      {line.effects && line.effects.length > 0 && (
                        <div className="flex items-start gap-2">
                          <span className="text-xs text-text-quaternary shrink-0 mt-0.5">后期</span>
                          <div className="flex flex-wrap gap-1.5">
                            {line.effects.map((ef, i) => (
                              <span
                                key={i}
                                className="text-xs px-2 py-0.5 rounded-full bg-accent-bg/15 text-accent border border-accent/20"
                              >
                                {ef.label}
                              </span>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  </div>
                )}

                {/* Actions */}
                <div className="flex items-center justify-between mt-3 pt-3 border-t border-border-subtle">
                  <div className="flex items-center gap-1.5">
                    <button
                      onClick={(e) => { e.stopPropagation(); handlePlay(line); }}
                      disabled={isPlayingThis}
                      className="flex items-center gap-1 px-2.5 py-1 rounded-md text-xs text-text-secondary hover:bg-bg-hover hover:text-text-primary transition-colors disabled:opacity-50"
                    >
                      {isPlayingThis ? <Loader2 className="w-3 h-3 animate-spin" /> : <Mic className="w-3 h-3" />}
                      {line.status === 'done' ? '试听' : '生成'}
                    </button>
                    <button className="flex items-center gap-1 px-2.5 py-1 rounded-md text-xs text-text-secondary hover:bg-bg-hover hover:text-text-primary transition-colors">
                      <RefreshCw className="w-3 h-3" />
                      重生成
                    </button>
                  </div>
                  <div className="flex items-center gap-1.5 text-xs text-text-quaternary">
                    {line.pauseAfterSec && (
                      <span className="flex items-center gap-1">
                        <Clock className="w-3 h-3" />
                        停顿 {line.pauseAfterSec}s
                      </span>
                    )}
                    <button className="p-1 rounded hover:bg-bg-hover transition-colors">
                      <MoreHorizontal className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>
              </div>
            </div>
          );
        })}

        <AddLineForm
          sceneId={scene.id}
          characters={project.characters}
          onAdd={(sceneId, charId, text, direction) => useProjectStore.getState().addLine(sceneId, charId, text, direction)}
        />
      </div>
    </div>
  );
}
