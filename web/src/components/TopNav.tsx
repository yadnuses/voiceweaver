import { Activity, Play, Settings, Download, Wand2, Save, FilePlus, Loader2 } from 'lucide-react';
import { useProjectStore } from '../store/useProjectStore';

export default function TopNav() {
  const { project, engineStatus, apiQuota, aiParse, isLoading } = useProjectStore();

  const statusColor = engineStatus === 'ready' ? 'bg-success' :
    engineStatus === 'connecting' ? 'bg-warning animate-pulse' : 'bg-error';

  const isEmpty = !project || project.scenes.length === 0;

  return (
    <header className="h-12 flex items-center justify-between px-4 border-b border-border-solid bg-bg-panel shrink-0">
      {/* Left */}
      <div className="flex items-center gap-3">
        <div className="flex items-center gap-2">
          <Activity className="w-5 h-5 text-accent" />
          <span className="text-sm font-medium text-text-primary tracking-tight">配音导演</span>
        </div>
        <div className="w-px h-5 bg-border-solid" />
        <div className="flex items-center gap-2 group cursor-pointer">
          <span className="text-sm text-text-secondary group-hover:text-text-primary transition-colors">
            {project?.title || '未命名项目'}
          </span>
          {!isEmpty && project && (
            <span className="text-xs text-text-quaternary">
              {project.characters.length}角色 · {project.scenes.length}场景
            </span>
          )}
        </div>
      </div>

      {/* Right */}
      <div className="flex items-center gap-2">
        {!isEmpty && (
          <>
            <button className="flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs text-text-secondary hover:bg-bg-hover hover:text-text-primary transition-colors">
              <Save className="w-3.5 h-3.5" />
              保存
            </button>
            <button className="flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs text-text-secondary hover:bg-bg-hover hover:text-text-primary transition-colors">
              <Settings className="w-3.5 h-3.5" />
              设置
            </button>

            <div className="w-px h-5 bg-border-solid mx-1" />

            <button
              onClick={() => aiParse()}
              disabled={isLoading}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs bg-accent-bg/20 text-accent hover:bg-accent-bg/30 transition-colors disabled:opacity-50"
            >
              {isLoading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Wand2 className="w-3.5 h-3.5" />}
              AI读取剧本
            </button>
            <button
              onClick={() => aiParse()}
              disabled={isLoading}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs bg-accent-bg/20 text-accent hover:bg-accent-bg/30 transition-colors disabled:opacity-50"
            >
              {isLoading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Wand2 className="w-3.5 h-3.5" />}
              编写分词
            </button>
            <button className="flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs text-text-secondary hover:bg-bg-hover hover:text-text-primary transition-colors">
              <Play className="w-3.5 h-3.5" />
              预览
            </button>
            <button className="flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs bg-accent-bg text-text-primary hover:bg-accent-hover transition-colors">
              <Download className="w-3.5 h-3.5" />
              导出
            </button>

            <div className="w-px h-5 bg-border-solid mx-1" />
          </>
        )}

        {isEmpty && (
          <button className="flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs bg-accent-bg text-text-primary hover:bg-accent-hover transition-colors">
            <FilePlus className="w-3.5 h-3.5" />
            新建项目
          </button>
        )}

        {/* Engine status */}
        <div className="flex items-center gap-2 text-xs text-text-tertiary">
          <span className={`w-2 h-2 rounded-full ${statusColor}`} />
          <span>cosyvoice就绪</span>
          <span className="text-text-quaternary">剩余 {apiQuota.toLocaleString()} 次</span>
        </div>
      </div>
    </header>
  );
}
