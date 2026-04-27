import { Eye, EyeOff, Volume2, VolumeX, Play, Square, RotateCcw, GripVertical, Music } from 'lucide-react';
import { useProjectStore } from '../store/useProjectStore';
import { useMemo, useState } from 'react';

const PIXELS_PER_SECOND = 40;
const TRACK_HEIGHT = 52;

export default function RightPanel() {
  const { tracks, selectedLineId, project, currentTime, totalDuration } = useProjectStore();
  const [trackVisibility, setTrackVisibility] = useState<Record<string, boolean>>({});
  const [trackMute, setTrackMute] = useState<Record<string, boolean>>({});

  const selectedLine = useMemo(() => {
    if (!project) return null;
    for (const scene of project.scenes) {
      const line = scene.lines.find(l => l.id === selectedLineId);
      if (line) return line;
    }
    return null;
  }, [project, selectedLineId]);

  const charMap = useMemo(() => {
    if (!project) return new Map();
    return new Map(project.characters.map(c => [c.id, c]));
  }, [project]);

  const toggleTrackVisible = (trackId: string) => {
    setTrackVisibility(prev => ({ ...prev, [trackId]: !prev[trackId] }));
  };

  const toggleTrackMute = (trackId: string) => {
    setTrackMute(prev => ({ ...prev, [trackId]: !prev[trackId] }));
  };

  const timelineWidth = Math.max(totalDuration * PIXELS_PER_SECOND, 600);

  const timeMarkers = useMemo(() => {
    const markers = [];
    const step = totalDuration > 60 ? 10 : 5;
    for (let t = 0; t <= totalDuration; t += step) {
      markers.push(t);
    }
    return markers;
  }, [totalDuration]);

  const isEmpty = !project || project.scenes.length === 0;

  return (
    <aside className="w-[400px] flex flex-col border-l border-border-solid bg-bg-panel shrink-0 select-none">
      {/* Empty State */}
      {isEmpty ? (
        <div className="flex-1 flex flex-col items-center justify-center px-6">
          <div className="relative inline-flex items-center justify-center w-16 h-16 mb-4">
            <div className="absolute inset-0 rounded-2xl bg-accent/5 border border-accent/10" />
            <Music className="w-6 h-6 text-accent/40" />
          </div>
          <p className="text-sm text-text-tertiary text-center">
            时间轴将在添加场景后显示
          </p>
        </div>
      ) : (
        <>
          {/* Tracks Header */}
          <div className="px-3 pt-3 pb-2 shrink-0">
            <h3 className="text-sm font-medium text-text-primary mb-2">轨道</h3>
            <div className="space-y-1">
              {tracks.map(track => (
                <div
                  key={track.id}
                  className="flex items-center gap-2 px-2 py-1.5 rounded-md hover:bg-bg-hover transition-colors"
                >
                  <span
                    className="w-2.5 h-2.5 rounded-sm shrink-0"
                    style={{ backgroundColor: track.clips[0]?.color || '#8a8f98' }}
                  />
                  <span className="text-xs text-text-secondary flex-1 truncate">{track.name}</span>
                  <span className="text-[10px] text-text-quaternary px-1.5 py-0.5 rounded bg-bg-canvas">
                    {track.type === 'dialog' ? '对白' : track.type === 'narration' ? '旁白' : track.type === 'sfx' ? '音效' : 'BGM'}
                  </span>
                  <button
                    onClick={() => toggleTrackVisible(track.id)}
                    className="p-1 rounded hover:bg-bg-elevated text-text-tertiary hover:text-text-secondary transition-colors"
                  >
                    {trackVisibility[track.id] ? <EyeOff className="w-3 h-3" /> : <Eye className="w-3 h-3" />}
                  </button>
                  <button
                    onClick={() => toggleTrackMute(track.id)}
                    className="p-1 rounded hover:bg-bg-elevated text-text-tertiary hover:text-text-secondary transition-colors"
                  >
                    {trackMute[track.id] ? <VolumeX className="w-3 h-3" /> : <Volume2 className="w-3 h-3" />}
                  </button>
                </div>
              ))}
            </div>
          </div>

          {/* Timeline */}
          <div className="flex-1 min-h-0 overflow-hidden flex flex-col border-t border-border-solid">
            <div className="flex-1 overflow-auto">
              {/* Ruler */}
              <div
                className="h-8 border-b border-border-solid relative flex items-end"
                style={{ width: timelineWidth, minWidth: '100%' }}
              >
                {timeMarkers.map(t => (
                  <div
                    key={t}
                    className="absolute bottom-0 flex flex-col items-center"
                    style={{ left: t * PIXELS_PER_SECOND }}
                  >
                    <div className="w-px h-2 bg-border-standard" />
                    <span className="text-[10px] text-text-quaternary font-mono -mb-0.5">{t}s</span>
                  </div>
                ))}
              </div>

              {/* Tracks */}
              <div style={{ width: timelineWidth, minWidth: '100%' }}>
                {tracks.map(track => (
                  <div
                    key={track.id}
                    className="border-b border-border-subtle relative"
                    style={{ height: TRACK_HEIGHT }}
                  >
                    <div className="absolute left-2 top-1/2 -translate-y-1/2 z-10">
                      <span className="text-[10px] text-text-quaternary bg-bg-panel/80 px-1 rounded">{track.name}</span>
                    </div>

                    {timeMarkers.map(t => (
                      <div
                        key={t}
                        className="absolute top-0 bottom-0 w-px bg-border-subtle"
                        style={{ left: t * PIXELS_PER_SECOND }}
                      />
                    ))}

                    {track.clips.map(clip => {
                      if (trackVisibility[track.id]) return null;
                      const isSelected = clip.lineId === selectedLineId;
                      const width = Math.max(clip.duration * PIXELS_PER_SECOND, 28);

                      return (
                        <div
                          key={clip.id}
                          className={`absolute top-1.5 h-[calc(100%-12px)] rounded-md border overflow-hidden cursor-grab active:cursor-grabbing transition-shadow ${
                            isSelected ? 'ring-1 ring-accent/50 shadow-lg' : ''
                          }`}
                          style={{
                            left: clip.startTime * PIXELS_PER_SECOND,
                            width,
                            backgroundColor: `${clip.color}20`,
                            borderColor: isSelected ? clip.color : `${clip.color}50`,
                          }}
                          onClick={(e) => {
                            e.stopPropagation();
                            if (clip.lineId) {
                              useProjectStore.getState().setSelectedLine(clip.lineId);
                            }
                          }}
                        >
                          <div className="absolute left-0 top-0 bottom-0 w-3 flex items-center justify-center opacity-0 hover:opacity-100 cursor-grab">
                            <GripVertical className="w-2.5 h-2.5 text-white/50" />
                          </div>

                          <div className="px-2 py-1 truncate flex items-center gap-1 h-full">
                            <span className="text-[10px] text-text-primary font-medium truncate">{clip.text}</span>
                            {width > 60 && (
                              <span className="text-[9px] text-text-quaternary shrink-0">{clip.duration.toFixed(1)}s</span>
                            )}
                          </div>

                          {clip.effects.length > 0 && (
                            <div className="absolute bottom-0.5 right-1 flex gap-0.5">
                              {clip.effects.map((_, i) => (
                                <div key={i} className="w-1 h-1 rounded-full bg-accent" />
                              ))}
                            </div>
                          )}
                        </div>
                      );
                    })}
                  </div>
                ))}

                {/* Playhead */}
                <div
                  className="absolute top-8 bottom-0 w-px bg-error z-30 pointer-events-none"
                  style={{ left: currentTime * PIXELS_PER_SECOND }}
                >
                  <div className="absolute -top-1 -translate-x-1/2 w-0 h-0 border-l-[5px] border-r-[5px] border-t-[6px] border-l-transparent border-r-transparent border-t-error" />
                </div>
              </div>
            </div>
          </div>

          {/* Selected Line Preview */}
          {selectedLine && (
            <div className="border-t border-border-solid p-3 shrink-0">
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs text-text-quaternary">
                  {charMap.get(selectedLine.characterId)?.name} — "{selectedLine.text}"
                </span>
                <span className="text-[10px] text-text-quaternary">
                  {selectedLine.duration?.toFixed(1) || '--'}s
                </span>
              </div>

              <div className="h-12 bg-bg-canvas rounded-md border border-border-standard mb-3 relative overflow-hidden">
                <div className="absolute inset-0 flex items-center justify-center gap-[2px]">
                  {Array.from({ length: 80 }).map((_, i) => {
                    const h = Math.sin(i * 0.25 + (selectedLine.text.length || 0)) * 0.4 + 0.5;
                    return (
                      <div
                        key={i}
                        className="w-[2px] rounded-full transition-all"
                        style={{
                          height: `${10 + h * 28}px`,
                          backgroundColor: i < 35 ? 'var(--color-accent)' : 'rgba(255,255,255,0.06)',
                        }}
                      />
                    );
                  })}
                </div>
                <div className="absolute top-0 bottom-0 w-px bg-error/60" style={{ left: '35%' }} />
              </div>

              <div className="flex items-center justify-center gap-3 mb-3">
                <button className="w-8 h-8 flex items-center justify-center rounded-full bg-bg-hover hover:bg-bg-elevated text-text-secondary hover:text-text-primary transition-colors">
                  <Play className="w-3.5 h-3.5" />
                </button>
                <button className="w-8 h-8 flex items-center justify-center rounded-full bg-bg-hover hover:bg-bg-elevated text-text-secondary hover:text-text-primary transition-colors">
                  <Square className="w-3.5 h-3.5" />
                </button>
                <button className="w-8 h-8 flex items-center justify-center rounded-full bg-bg-hover hover:bg-bg-elevated text-text-secondary hover:text-text-primary transition-colors">
                  <RotateCcw className="w-3.5 h-3.5" />
                </button>
              </div>

              {selectedLine.effects && selectedLine.effects.length > 0 && (
                <div className="space-y-1.5 mb-2">
                  {selectedLine.effects.map((ef, i) => (
                    <div key={i} className="flex items-center justify-between text-xs py-1 px-2 rounded bg-bg-canvas">
                      <span className="text-text-secondary">{ef.label}</span>
                      <button className="text-text-quaternary hover:text-text-secondary transition-colors text-[10px]">参数 ▸</button>
                    </div>
                  ))}
                </div>
              )}

              {selectedLine.instruction && (
                <div className="mt-2 pt-2 border-t border-border-subtle">
                  <span className="text-[10px] text-text-quaternary">指令: </span>
                  <span className="text-xs text-text-secondary">{selectedLine.instruction}</span>
                </div>
              )}
            </div>
          )}
        </>
      )}
    </aside>
  );
}
