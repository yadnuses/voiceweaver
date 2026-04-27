import TopNav from './components/TopNav';
import LeftPanel from './components/LeftPanel';
import ScriptEditor from './components/ScriptEditor';
import RightPanel from './components/RightPanel';
import BottomPlayer from './components/BottomPlayer';

function App() {
  return (
    <div className="h-screen flex flex-col bg-bg-canvas text-text-primary">
      <TopNav />
      <div className="flex-1 flex min-h-0">
        <LeftPanel />
        <ScriptEditor />
        <RightPanel />
      </div>
      <BottomPlayer />
    </div>
  );
}

export default App;
