import React, { useEffect, useState } from 'react';

/**
 * MetaViewer Component - Real-time agent metadata dashboard
 * Displays current project state, active modules, agent signatures, and next actions
 * Auto-refreshes every 30 seconds for live coordination
 */
export default function MetaViewer() {
  const [meta, setMeta] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [lastUpdated, setLastUpdated] = useState(null);

  const fetchMetadata = async () => {
    try {
      setLoading(true);
      const response = await fetch('/meta');
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }
      const data = await response.json();
      setMeta(data);
      setLastUpdated(new Date().toLocaleTimeString());
      setError(null);
    } catch (err) {
      setError(err.message);
      console.error('Failed to fetch metadata:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchMetadata();
    
    // Auto-refresh every 30 seconds
    const interval = setInterval(fetchMetadata, 30000);
    return () => clearInterval(interval);
  }, []);

  const getStatusColor = () => {
    if (error) return '#ef4444';
    if (meta?.build_status === 'deployed') return '#4ade80';
    if (meta?.build_status === 'building') return '#facc15';
    return '#6b7280';
  };

  if (loading && !meta) {
    return (
      <div className="meta-viewer loading">
        <div className="loading-spinner"></div>
        <p>Loading agent metadata...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="meta-viewer error">
        <h3>⚠️ Metadata Error</h3>
        <p>{error}</p>
        <button onClick={fetchMetadata} className="retry-btn">
          Retry Connection
        </button>
      </div>
    );
  }

  if (!meta) {
    return (
      <div className="meta-viewer empty">
        <h3>No Metadata Available</h3>
        <p>Agent metadata sync not configured</p>
      </div>
    );
  }

  return (
    <div className="meta-viewer">
      <div className="meta-header">
        <h2>
          <span 
            className="status-dot" 
            style={{ backgroundColor: getStatusColor() }}
          ></span>
          {meta.project} v{meta.version}
        </h2>
        <div className="meta-info">
          <p>Last Updated: {new Date(meta.last_updated).toLocaleString()}</p>
          {lastUpdated && <p>Refreshed: {lastUpdated}</p>}
        </div>
      </div>

      <div className="meta-grid">
        <div className="meta-card">
          <h3>Build Status</h3>
          <div className="status-badge" data-status={meta.build_status}>
            {meta.build_status}
          </div>
          {meta.replit_url && (
            <a 
              href={meta.replit_url} 
              target="_blank" 
              rel="noopener noreferrer"
              className="preview-link"
            >
              🔗 Live Preview
            </a>
          )}
        </div>

        <div className="meta-card">
          <h3>Active Modules</h3>
          <div className="module-tags">
            {meta.active_modules.map(module => (
              <span key={module} className="module-tag">
                {module}
              </span>
            ))}
          </div>
        </div>

        <div className="meta-card">
          <h3>Agent Signatures</h3>
          <ul className="agent-list">
            {Object.entries(meta.agent_signatures).map(([agent, signature]) => (
              <li key={agent} className="agent-item">
                <strong className="agent-name">{agent}:</strong>
                <span className="agent-signature">{signature}</span>
              </li>
            ))}
          </ul>
        </div>

        <div className="meta-card">
          <h3>Technical Stack</h3>
          {Object.entries(meta.technical_stack).map(([key, value]) => (
            <p key={key}>
              <strong>{key.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())}:</strong> {value}
            </p>
          ))}
        </div>

        <div className="meta-card">
          <h3>Current State</h3>
          {Object.entries(meta.current_state).map(([key, value]) => (
            <p key={key}>
              <strong>{key.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())}:</strong> {value}
            </p>
          ))}
        </div>

        <div className="meta-card next-actions">
          <h3>Next Actions</h3>
          <ul className="action-list">
            {meta.next_actions.map((action, index) => (
              <li key={index} className="action-item">
                <span className="action-bullet">▸</span>
                {action}
              </li>
            ))}
          </ul>
        </div>
      </div>

      <div className="meta-footer">
        <p className="strategic-position">
          <strong>Strategic Positioning:</strong> {meta.strategic_positioning}
        </p>
        <button onClick={fetchMetadata} className="refresh-btn">
          🔄 Refresh Metadata
        </button>
      </div>
    </div>
  );
}