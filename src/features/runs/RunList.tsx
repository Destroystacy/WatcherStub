import React, { useState, useEffect } from 'react';
import { Card } from '../../components/Card';
import { SkeletonTable } from '../../components/SkeletonRow';
import { useToast } from '../../components/Toast';
import { api, Run } from '../../modules/api';

interface RunListProps {
  onRunSelect: (run: Run) => void;
}

export const RunList: React.FC<RunListProps> = ({ onRunSelect }) => {
  const [runs, setRuns] = useState<Run[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const { addToast } = useToast();

  const fetchRuns = async () => {
    try {
      setError(null);
      const data = await api.get<Run[]>('/api/runs?limit=20');
      setRuns(data);
    } catch (err) {
      const errorMsg = err instanceof Error ? err.message : 'Failed to fetch runs';
      setError(errorMsg);
      addToast({
        type: 'error',
        message: `Failed to load runs: ${errorMsg}`,
        action: {
          label: 'Retry',
          onClick: fetchRuns
        }
      });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchRuns();
  }, []);

  const triggerExecution = async (prompt: string = '', agentId?: string) => {
    try {
      // Optimistic UI - add pending run immediately
      const optimisticRun: Run = {
        run_id: `pending_${Date.now()}`,
        agent_id: agentId || 'default',
        status: 'QUEUED',
        ts: new Date().toISOString()
      };
      
      setRuns(prev => [optimisticRun, ...prev]);

      // Make actual API call
      const response = await api.post<{ run_id: string; status: string }>('/api/runs', {
        prompt,
        agent_id: agentId
      });

      // Replace optimistic run with real response
      setRuns(prev => prev.map(run => 
        run.run_id === optimisticRun.run_id 
          ? { ...optimisticRun, run_id: response.run_id, status: response.status as Run['status'] }
          : run
      ));

      addToast({
        type: 'success',
        message: `Execution started: ${response.run_id}`
      });

    } catch (err) {
      // Remove optimistic run on error
      setRuns(prev => prev.filter(run => !run.run_id.startsWith('pending_')));
      
      const errorMsg = err instanceof Error ? err.message : 'Failed to trigger execution';
      addToast({
        type: 'error',
        message: `Failed to start execution: ${errorMsg}`,
        action: {
          label: 'Retry',
          onClick: () => triggerExecution(prompt, agentId)
        }
      });
    }
  };

  const getStatusColor = (status: Run['status']) => {
    switch (status) {
      case 'SUCCESS': return 'text-success';
      case 'ERROR': return 'text-error';
      case 'RUNNING': case 'STEP': return 'text-warning';
      case 'QUEUED': return 'text-pending';
      default: return 'text-text-muted';
    }
  };

  const getStatusIcon = (status: Run['status']) => {
    switch (status) {
      case 'SUCCESS': return '✓';
      case 'ERROR': return '✗';
      case 'RUNNING': case 'STEP': return '⟳';
      case 'QUEUED': return '○';
      default: return '?';
    }
  };

  if (loading) {
    return (
      <Card>
        <h2 className="text-lg font-semibold mb-4">Executions</h2>
        <SkeletonTable rows={5} />
      </Card>
    );
  }

  return (
    <Card>
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-lg font-semibold">Executions</h2>
        <button
          onClick={() => triggerExecution('Quick execution test')}
          className="bg-accent hover:bg-accent-hover text-white px-4 py-2 rounded-[var(--radius-sm)] transition-colors"
        >
          Trigger Execution
        </button>
      </div>

      {error && (
        <div className="bg-error/10 border border-error/20 rounded-[var(--radius-sm)] p-3 mb-4">
          <p className="text-error text-sm">{error}</p>
          <button
            onClick={fetchRuns}
            className="text-error underline hover:no-underline text-sm mt-1"
          >
            Retry
          </button>
        </div>
      )}

      {runs.length === 0 ? (
        <div className="text-center py-8 text-text-muted">
          <div className="text-4xl mb-2">🚀</div>
          <h3 className="text-lg font-medium mb-2">No executions yet</h3>
          <p className="text-sm mb-4">Trigger your first execution to see runs appear here.</p>
          <button
            onClick={() => triggerExecution('First execution')}
            className="bg-accent hover:bg-accent-hover text-white px-6 py-2 rounded-[var(--radius)] transition-colors"
          >
            Create First Run
          </button>
        </div>
      ) : (
        <div className="space-y-2">
          {runs.map(run => (
            <div
              key={run.run_id}
              onClick={() => onRunSelect(run)}
              className="p-3 border border-border rounded-[var(--radius-sm)] hover:border-border-strong cursor-pointer transition-colors"
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-3">
                  <span className={`text-lg ${getStatusColor(run.status)}`}>
                    {getStatusIcon(run.status)}
                  </span>
                  <div>
                    <div className="font-medium text-sm">{run.run_id}</div>
                    <div className="text-xs text-text-muted">
                      Agent: {run.agent_id} • {new Date(run.ts).toLocaleString()}
                    </div>
                  </div>
                </div>
                
                <div className="flex items-center space-x-2">
                  <span className={`px-2 py-1 rounded-full text-xs font-medium ${getStatusColor(run.status)}`}>
                    {run.status}
                  </span>
                  {run.progress && (
                    <div className="text-xs text-text-muted">
                      {Math.round(run.progress * 100)}%
                    </div>
                  )}
                </div>
              </div>
              
              {run.checkpoint_id && (
                <div className="mt-2 text-xs text-text-muted">
                  Checkpoint: {run.checkpoint_id}
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </Card>
  );
};

export default RunList;