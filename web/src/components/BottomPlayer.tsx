import { Play, Pause, SkipBack, SkipForward, Volume2 } from 'lucide-react';
import { useProjectStore } from '../store/useProjectStore';

function formatTime(seconds: number): string {
  const m = Math.floor(seconds / 60);
  const s = Math.floor(seconds % 60);
  return `${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`;
}

export default function BottomPlayer() {
  const { isPlaying, currentTime, totalDuration, togglePlay, setCurrentTime } = useProjectStore();

  const progress = totalDuration > 0 ? (currentTime / totalDuration) * 100 : 0;

  return (
    <div className="h-16 flex items-center px-4 gap-4 border-t border-border-solid bg-bg-panel shrink-0">
      {/* Controls */}
      <div className="flex items-center gap-2">
        <button className="w-9 h-9 flex items-center justify-center rounded-full bg-bg-hover hover:bg-bg-elevated transition-colors text-text-secondary hover:text-text-primary">
          <SkipBack className="w-4 h-4" />
        </button>
        <button
          onClick={togglePlay}
          className="w-10 h-10 flex items-center justify-center rounded-full bg-accent-bg hover:bg-accent-hover transition-colors text-white"
        >
          {isPlaying ? <Pause className="w-4 h-4" /> : <Play className="w-4 h-4 ml-0.5" />}
        </button>
        <button className="w-9 h-9 flex items-center justify-center rounded-full bg-bg-hover hover:bg-bg-elevated transition-colors text-text-secondary hover:text-text-primary">
          <SkipForward className="w-4 h-4" />
        </button>
      </div>

      {/* Progress */}
      <div className="flex-1 flex items-center gap-3">
        <span className="text-xs font-mono text-text-tertiary w-10 text-right">{formatTime(currentTime)}</span>
        <div
          className="flex-1 h-1 rounded-full bg-border-solid cursor-pointer relative group"
          onClick={(e) => {
            const rect = e.currentTarget.getBoundingClientRect();
            const pct = (e.clientX - rect.left) / rect.width;
            setCurrentTime(pct * totalDuration);
          }}
        >
          <div
            className="h-full rounded-full bg-accent transition-all"
            style={{ width: `${progress}%` }}
          />
          <div
            className="absolute top-1/2 -translate-y-1/2 w-3 h-3 rounded-full bg-accent opacity-0 group-hover:opacity-100 transition-opacity"
            style={{ left: `${progress}%`, transform: 'translate(-50%, -50%)' }}
          />
        </div>
        <span className="text-xs font-mono text-text-tertiary w-10">{formatTime(totalDuration)}</span>
      </div>

      {/* Volume */}
      <div className="flex items-center gap-2 w-24">
        <Volume2 className="w-4 h-4 text-text-tertiary" />
        <div className="flex-1 h-1 rounded-full bg-border-solid">
          <div className="h-full w-3/4 rounded-full bg-text-tertiary" />
        </div>
      </div>
    </div>
  );
}
