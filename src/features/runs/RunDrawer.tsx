import React, { useState, useEffect } from 'react';
import { Card } from '../../components/Card';
import { SkeletonCard } from '../../components/SkeletonRow';
import { useToast } from '../../components/Toast';
import { api, Run, RunDetail, Step, LogsResponse } from '../../modules/api';

interface RunDrawerProps {
  run: Run | null;
  onClose: () => void;
}

export const RunDrawer: React.FC<RunDrawerProps> = ({ run, onClose }) => {
  const [runDetail, setRunDetail] = useState<RunDetail | null>(null);
  const [steps, setSteps] = useState<Step[]>([]);
  const [logs, setLogs] = useState<string[]>([]);
  const [loading, setLoading] = useState(false);
  const [activeTab, setActiveTab] = useState<'overview' | 'steps' | 'logs'>('overview');
  const { addToast } = useToast();

  useEffect(() => {
    if (run) {
      fetchRunDetails();
    }
  }, [run]);

  const fetchRunDetails = async () => {
    if (!run) return;
    
    setLoading(true);
    try {
      const [detailData, stepsData] = await Promise.all([
        api.get<RunDetail>(`/api/runs/${run.run_id}`),
        api.get<Step[]>(`/api/runs/${run.run_id}/steps`)
      ]);
      
      setRunDetail(detailData);
      setSteps(stepsData);
    } catch (err) {
      addToast({
        type: 'error',
        message: 'Failed to load run details'
      });
    } finally {
      setLoading(false);
    }
  };

  const fetchLogs = async () => {
    if (!run) return;
    
    try {
      const logsData = await api.get<LogsResponse>(`/api/logs?run_id=${run.run_id}&offset=0`);
      setLogs(logsData.lines);
    } catch (err) {
      addToast({
        type: 'error',
        message: 'Failed to load logs'
      });
    }
  };

  const createCheckpoint = async () => {
    if (!run) return;
    
    try {
      const response = await api.post<{ checkpoint_id: string }>(`/api/runs/${run.run_id}/checkpoint`);
      addToast({
        type: 'success',
        message: `Checkpoint created: ${response.checkpoint_id}`
      });
      
      // Update run detail with checkpoint
      if (runDetail) {
        setRunDetail({
          ...runDetail,
          checkpoint_id: response.checkpoint_id
        });
      }
    } catch (err) {
      addToast({
        type: 'error',
        message: 'Failed to create checkpoint'
      });
    }
  };

  const viewReport = async () => {
    if (!run) return;
    
    try {
      const response = await api.get<{ url: string }>(`/api/reports/${run.run_id}`);
      window.open(response.url, '_blank');
    } catch (err) {
      addToast({
        type: 'error',
        message: 'Failed to load report'
      });
    }
  };

  if (!run) return null;

  const formatDuration = (ms: number) => {
    if (ms < 1000) return `${ms}ms`;
    if (ms < 60000) return `${(ms / 1000).toFixed(1)}s`;
    return `${(ms / 60000).toFixed(1)}m`;
  };

  const getStepIcon = (step: Step) => {
    if (!step.ok) return '❌';
    switch (step.kind) {
      case 'plan': return '📋';
      case 'tool': return '🔧';
      case 'call': return '📞';
      default: return '▶️';
    }
  };

  return (
    <div className="fixed inset-0 bg-black/50 z-[var(--z-modal)] lg:relative lg:bg-transparent">
      <div className="absolute right-0 top-0 h-full w-full lg:w-96 bg-bg border-l border-border overflow-y-auto">
        <div className="p-4">
          {/* Header */}
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold">Run Details</h2>
            <button
              onClick={onClose}
              className="text-text-muted hover:text-text p-1"
            >
              ✕
            </button>
          </div>

          {/* Tabs */}
          <div className="flex border-b border-border mb-4">
            {(['overview', 'steps', 'logs'] as const).map(tab => (
              <button
                key={tab}
                onClick={() => {
                  setActiveTab(tab);
                  if (tab === 'logs' && logs.length === 0) {
                    fetchLogs();
                  }
                }}
                className={`px-3 py-2 text-sm capitalize border-b-2 transition-colors ${
                  activeTab === tab
                    ? 'border-accent text-accent'
                    : 'border-transparent text-text-muted hover:text-text'
                }`}
              >
                {tab}
              </button>
            ))}
          </div>

          {loading ? (
            <SkeletonCard />
          ) : (
            <>
              {/* Overview Tab */}
              {activeTab === 'overview' && (
                <div className="space-y-4">
                  <Card>
                    <div className="space-y-3">
                      <div>
                        <label className="text-xs text-text-muted uppercase tracking-wide">Run ID</label>
                        <p className="font-mono text-sm">{run.run_id}</p>
                      </div>
                      
                      <div>
                        <label className="text-xs text-text-muted uppercase tracking-wide">Status</label>
                        <p className="text-sm">
                          <span className={`px-2 py-1 rounded-full text-xs font-medium ${
                            run.status === 'SUCCESS' ? 'bg-success text-white' :
                            run.status === 'ERROR' ? 'bg-error text-white' :
                            run.status === 'RUNNING' || run.status === 'STEP' ? 'bg-warning text-white' :
                            'bg-pending text-white'
                          }`}>
                            {run.status}
                          </span>
                        </p>
                      </div>

                      <div>
                        <label className="text-xs text-text-muted uppercase tracking-wide">Agent</label>
                        <p className="text-sm">{run.agent_id}</p>
                      </div>

                      <div>
                        <label className="text-xs text-text-muted uppercase tracking-wide">Started</label>
                        <p className="text-sm">{new Date(run.ts).toLocaleString()}</p>
                      </div>

                      {runDetail?.prompt && (
                        <div>
                          <label className="text-xs text-text-muted uppercase tracking-wide">Prompt</label>
                          <p className="text-sm bg-card p-2 rounded border">{runDetail.prompt}</p>
                        </div>
                      )}

                      {run.progress !== undefined && (
                        <div>
                          <label className="text-xs text-text-muted uppercase tracking-wide">Progress</label>
                          <div className="flex items-center space-x-2">
                            <div className="flex-1 bg-border rounded-full h-2">
                              <div 
                                className="bg-accent h-2 rounded-full transition-all duration-300"
                                style={{ width: `${(run.progress || 0) * 100}%` }}
                              />
                            </div>
                            <span className="text-xs text-text-muted">
                              {Math.round((run.progress || 0) * 100)}%
                            </span>
                          </div>
                        </div>
                      )}

                      {runDetail?.error && (
                        <div>
                          <label className="text-xs text-text-muted uppercase tracking-wide">Error</label>
                          <p className="text-sm text-error bg-error/10 p-2 rounded border border-error/20">
                            {runDetail.error}
                          </p>
                        </div>
                      )}
                    </div>
                  </Card>

                  {/* Actions */}
                  <div className="space-y-2">
                    <button
                      onClick={createCheckpoint}
                      className="w-full bg-accent hover:bg-accent-hover text-white py-2 px-4 rounded-[var(--radius)] transition-colors"
                    >
                      Create Checkpoint
                    </button>
                    
                    <button
                      onClick={viewReport}
                      className="w-full border border-border hover:border-border-strong py-2 px-4 rounded-[var(--radius)] transition-colors"
                    >
                      View Report
                    </button>

                    {runDetail?.checkpoint_id && (
                      <div className="text-xs text-text-muted p-2 bg-card rounded">
                        Checkpoint: {runDetail.checkpoint_id}
                      </div>
                    )}
                  </div>
                </div>
              )}

              {/* Steps Tab */}
              {activeTab === 'steps' && (
                <div className="space-y-2">
                  {steps.length === 0 ? (
                    <div className="text-center py-8 text-text-muted">
                      <p>No steps recorded yet</p>
                    </div>
                  ) : (
                    steps.map((step, index) => (
                      <Card key={index} padding="sm">
                        <div className="flex items-center justify-between">
                          <div className="flex items-center space-x-2">
                            <span className="text-lg">{getStepIcon(step)}</span>
                            <div>
                              <div className="font-medium text-sm">{step.name}</div>
                              <div className="text-xs text-text-muted capitalize">
                                {step.kind} • {formatDuration(step.latency_ms)}
                              </div>
                            </div>
                          </div>
                          <span className={`text-xs ${step.ok ? 'text-success' : 'text-error'}`}>
                            {step.ok ? 'OK' : 'FAIL'}
                          </span>
                        </div>
                      </Card>
                    ))
                  )}
                </div>
              )}

              {/* Logs Tab */}
              {activeTab === 'logs' && (
                <Card padding="sm">
                  {logs.length === 0 ? (
                    <div className="text-center py-8 text-text-muted">
                      <p>No logs available</p>
                      <button
                        onClick={fetchLogs}
                        className="mt-2 text-accent hover:underline text-sm"
                      >
                        Refresh
                      </button>
                    </div>
                  ) : (
                    <div className="space-y-1 max-h-96 overflow-y-auto">
                      {logs.map((line, index) => (
                        <div key={index} className="text-xs font-mono text-text-secondary">
                          {line}
                        </div>
                      ))}
                    </div>
                  )}
                </Card>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
};

export default RunDrawer;