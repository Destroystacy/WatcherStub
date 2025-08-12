import React, { useState, useEffect } from 'react';
import { ToastProvider } from './components/Toast';
import { HealthChecker, api } from './modules/api';
import { useUIState } from './state/ui';
import RunList from './features/runs/RunList';
import RunDrawer from './features/runs/RunDrawer';
import AgentList from './features/agents/AgentList';
import { Run } from './modules/api';

import './theme/tokens.css';

const AbrahamMobileAgent: React.FC = () => {
  const [uiState, uiManager] = useUIState();
  const [selectedRun, setSelectedRun] = useState<Run | null>(null);
  const [isHealthy, setIsHealthy] = useState(true);
  const [healthChecker] = useState(() => new HealthChecker(api, setIsHealthy));

  useEffect(() => {
    healthChecker.start();
    return () => healthChecker.stop();
  }, [healthChecker]);

  useEffect(() => {
    // Apply initial theme
    document.documentElement.setAttribute('data-theme', uiState.theme);
  }, [uiState.theme]);

  const handleRunSelect = (run: Run) => {
    setSelectedRun(run);
  };

  const handleCloseDrawer = () => {
    setSelectedRun(null);
  };

  return (
    <ToastProvider>
      <div className={`min-h-screen bg-[var(--bg)] text-[var(--text)] font-sans ${
        uiState.mode === 'mobile' ? 'mobile-layout' : 'desktop-layout'
      }`}>
        {/* Header */}
        <header className="sticky top-0 bg-[var(--bg)] border-b border-[var(--border)] z-[var(--z-sticky)] p-4">
          <div className="flex items-center justify-between max-w-7xl mx-auto">
            <div className="flex items-center space-x-3">
              <h1 className="text-xl font-bold text-[var(--accent)]">Abraham</h1>
              <div className="flex items-center space-x-2">
                <div className={`w-2 h-2 rounded-full ${
                  isHealthy ? 'bg-[var(--success)]' : 'bg-[var(--error)]'
                }`} />
                <span className="text-sm text-[var(--text-muted)]">
                  {isHealthy ? 'Online' : 'Offline'}
                </span>
              </div>
            </div>

            <div className="flex items-center space-x-2">
              {/* Mode Toggle */}
              <button
                onClick={() => uiManager.toggleMode()}
                className="p-2 rounded-[var(--radius-sm)] border border-[var(--border)] hover:border-[var(--border-strong)] transition-colors"
                title={`Switch to ${uiState.mode === 'mobile' ? 'desktop' : 'mobile'} mode`}
              >
                {uiState.mode === 'mobile' ? '🖥️' : '📱'}
              </button>

              {/* Settings */}
              <button
                onClick={() => uiManager.toggleSidebar()}
                className="p-2 rounded-[var(--radius-sm)] border border-[var(--border)] hover:border-[var(--border-strong)] transition-colors"
                title="Settings"
              >
                ⚙️
              </button>
            </div>
          </div>
        </header>

        {/* Main Content */}
        <main className="max-w-7xl mx-auto p-4">
          <div className={`grid gap-6 ${
            uiState.mode === 'mobile' 
              ? 'grid-cols-1' 
              : selectedRun 
                ? 'grid-cols-1 lg:grid-cols-3' 
                : 'grid-cols-1 lg:grid-cols-2'
          }`}>
            
            {/* Agents Section */}
            <div className={uiState.mode === 'desktop' && !selectedRun ? 'lg:col-span-1' : ''}>
              <AgentList />
            </div>

            {/* Runs Section */}
            <div className={uiState.mode === 'desktop' && selectedRun ? 'lg:col-span-2' : ''}>
              <RunList onRunSelect={handleRunSelect} />
            </div>

            {/* Run Drawer - Desktop */}
            {selectedRun && uiState.mode === 'desktop' && (
              <div className="lg:col-span-1">
                <RunDrawer run={selectedRun} onClose={handleCloseDrawer} />
              </div>
            )}
          </div>
        </main>

        {/* Run Drawer - Mobile Overlay */}
        {selectedRun && uiState.mode === 'mobile' && (
          <RunDrawer run={selectedRun} onClose={handleCloseDrawer} />
        )}

        {/* Health Status Banner */}
        {!isHealthy && (
          <div className="fixed bottom-4 left-4 right-4 bg-[var(--error)] text-white p-3 rounded-[var(--radius)] shadow-lg z-[var(--z-toast)]">
            <div className="flex items-center justify-between">
              <span className="text-sm font-medium">System offline - retrying...</span>
              <button
                onClick={() => window.location.reload()}
                className="text-sm underline hover:no-underline"
              >
                Reload
              </button>
            </div>
          </div>
        )}

        {/* Sidebar - Settings Panel */}
        {uiState.sidebarOpen && (
          <div className="fixed inset-0 bg-black/50 z-[var(--z-modal)]" onClick={() => uiManager.setSidebarOpen(false)}>
            <div className="absolute right-0 top-0 h-full w-80 bg-[var(--card)] border-l border-[var(--border)] p-6" onClick={e => e.stopPropagation()}>
              <div className="flex items-center justify-between mb-6">
                <h2 className="text-lg font-semibold">Settings</h2>
                <button
                  onClick={() => uiManager.setSidebarOpen(false)}
                  className="text-[var(--text-muted)] hover:text-[var(--text)]"
                >
                  ✕
                </button>
              </div>

              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium mb-2">Display Mode</label>
                  <div className="flex rounded-[var(--radius)] border border-[var(--border)] overflow-hidden">
                    <button
                      onClick={() => uiManager.setMode('mobile')}
                      className={`flex-1 py-2 px-3 text-sm ${
                        uiState.mode === 'mobile' 
                          ? 'bg-[var(--accent)] text-white' 
                          : 'bg-transparent text-[var(--text-muted)] hover:text-[var(--text)]'
                      }`}
                    >
                      Mobile
                    </button>
                    <button
                      onClick={() => uiManager.setMode('desktop')}
                      className={`flex-1 py-2 px-3 text-sm ${
                        uiState.mode === 'desktop' 
                          ? 'bg-[var(--accent)] text-white' 
                          : 'bg-transparent text-[var(--text-muted)] hover:text-[var(--text)]'
                      }`}
                    >
                      Desktop
                    </button>
                  </div>
                </div>

                <div>
                  <label className="block text-sm font-medium mb-2">Theme</label>
                  <select
                    value={uiState.theme}
                    onChange={(e) => uiManager.setTheme(e.target.value as 'dark' | 'light')}
                    className="w-full p-2 rounded-[var(--radius-sm)] border border-[var(--border)] bg-[var(--bg)] text-[var(--text)]"
                  >
                    <option value="dark">Dark</option>
                    <option value="light">Light</option>
                  </select>
                </div>

                <div className="pt-4 border-t border-[var(--border)]">
                  <div className="text-xs text-[var(--text-muted)] space-y-1">
                    <p>Version: 0.2.1</p>
                    <p>Status: {isHealthy ? 'Online' : 'Offline'}</p>
                    <p>Mode: {uiState.mode}</p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </ToastProvider>
  );
};

export default AbrahamMobileAgent;