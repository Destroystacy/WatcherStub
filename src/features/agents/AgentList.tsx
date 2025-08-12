import React, { useState, useEffect } from 'react';
import { Card } from '../../components/Card';
import { SkeletonTable } from '../../components/SkeletonRow';
import { useToast } from '../../components/Toast';
import { api, Agent } from '../../modules/api';

export const AgentList: React.FC = () => {
  const [agents, setAgents] = useState<Agent[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const { addToast } = useToast();

  const fetchAgents = async () => {
    try {
      setError(null);
      const data = await api.get<Agent[]>('/api/agents');
      setAgents(data);
    } catch (err) {
      const errorMsg = err instanceof Error ? err.message : 'Failed to fetch agents';
      setError(errorMsg);
      addToast({
        type: 'error',
        message: `Failed to load agents: ${errorMsg}`,
        action: {
          label: 'Retry',
          onClick: fetchAgents
        }
      });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAgents();
  }, []);

  const getCapabilityColor = (capability: string) => {
    // Color coding for different capability types
    const colorMap: Record<string, string> = {
      'RAG': 'bg-blue-500/20 text-blue-300',
      'Slack': 'bg-green-500/20 text-green-300',
      'PO-Parse': 'bg-yellow-500/20 text-yellow-300',
      'Database': 'bg-purple-500/20 text-purple-300',
      'API': 'bg-orange-500/20 text-orange-300',
      'Search': 'bg-teal-500/20 text-teal-300',
    };
    
    return colorMap[capability] || 'bg-accent-light text-accent';
  };

  if (loading) {
    return (
      <Card>
        <h2 className="text-lg font-semibold mb-4">Agents</h2>
        <SkeletonTable rows={3} />
      </Card>
    );
  }

  return (
    <Card>
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-lg font-semibold">Agents</h2>
        <button
          onClick={fetchAgents}
          className="text-text-muted hover:text-text p-1"
          title="Refresh agents"
        >
          ↻
        </button>
      </div>

      {error && (
        <div className="bg-error/10 border border-error/20 rounded-[var(--radius-sm)] p-3 mb-4">
          <p className="text-error text-sm">{error}</p>
          <button
            onClick={fetchAgents}
            className="text-error underline hover:no-underline text-sm mt-1"
          >
            Retry
          </button>
        </div>
      )}

      {agents.length === 0 ? (
        <div className="text-center py-8 text-text-muted">
          <div className="text-4xl mb-2">🤖</div>
          <h3 className="text-lg font-medium mb-2">No agents available</h3>
          <p className="text-sm">Agents will appear here when the system is running.</p>
        </div>
      ) : (
        <div className="space-y-3">
          {agents.map(agent => (
            <div
              key={agent.id}
              className="p-4 border border-border rounded-[var(--radius)] hover:border-border-strong transition-colors"
            >
              <div className="flex items-start justify-between mb-3">
                <div>
                  <h3 className="font-medium text-base">{agent.name}</h3>
                  <p className="text-sm text-text-muted font-mono">{agent.id}</p>
                </div>
                <div className="w-3 h-3 bg-success rounded-full" title="Online" />
              </div>

              {agent.caps.length > 0 && (
                <div>
                  <label className="text-xs text-text-muted uppercase tracking-wide mb-2 block">
                    Capabilities
                  </label>
                  <div className="flex flex-wrap gap-2">
                    {agent.caps.map((cap, index) => (
                      <span
                        key={index}
                        className={`px-2 py-1 rounded-full text-xs font-medium ${getCapabilityColor(cap)}`}
                      >
                        {cap}
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </Card>
  );
};

export default AgentList;