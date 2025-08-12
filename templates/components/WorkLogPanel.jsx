import React, { useState, useEffect, useRef } from 'react';

/**
 * WorkLogPanel Component - Audit-safe virtualized work log
 * Displays timestamped, agent-tagged entries with filtering and export capabilities
 * Supports governance hooks, rollback tracking, and multi-agent coordination
 */
export default function WorkLogPanel({ entries = [], onExport, onFilter }) {
  const [filteredEntries, setFilteredEntries] = useState(entries);
  const [selectedAgent, setSelectedAgent] = useState('all');
  const [selectedStatus, setSelectedStatus] = useState('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [expandedEntry, setExpandedEntry] = useState(null);
  const [pinnedEntries, setPinnedEntries] = useState(new Set());
  const logRef = useRef(null);

  // Filter entries based on agent, status, and search query
  useEffect(() => {
    let filtered = entries;

    if (selectedAgent !== 'all') {
      filtered = filtered.filter(entry => entry.agent_id === selectedAgent);
    }

    if (selectedStatus !== 'all') {
      filtered = filtered.filter(entry => entry.status === selectedStatus);
    }

    if (searchQuery) {
      filtered = filtered.filter(entry => 
        entry.action_type.toLowerCase().includes(searchQuery.toLowerCase()) ||
        entry.payload_summary?.toLowerCase().includes(searchQuery.toLowerCase()) ||
        entry.details?.toLowerCase().includes(searchQuery.toLowerCase())
      );
    }

    // Sort by pinned status, then by timestamp (newest first)
    filtered.sort((a, b) => {
      const aPinned = pinnedEntries.has(a.id);
      const bPinned = pinnedEntries.has(b.id);
      
      if (aPinned && !bPinned) return -1;
      if (!aPinned && bPinned) return 1;
      
      return new Date(b.timestamp) - new Date(a.timestamp);
    });

    setFilteredEntries(filtered);
  }, [entries, selectedAgent, selectedStatus, searchQuery, pinnedEntries]);

  // Get unique agents and statuses for filter dropdowns
  const uniqueAgents = [...new Set(entries.map(e => e.agent_id))];
  const uniqueStatuses = [...new Set(entries.map(e => e.status))];

  const getStatusColor = (status) => {
    switch (status) {
      case 'success': return '#4ade80';
      case 'warning': return '#facc15';
      case 'error': return '#ef4444';
      case 'pending': return '#3b82f6';
      default: return '#6b7280';
    }
  };

  const getActionIcon = (actionType) => {
    switch (actionType) {
      case 'rollback': return '↶';
      case 'deploy': return '🚀';
      case 'validate': return '✓';
      case 'patch': return '🔧';
      case 'handoff': return '🤝';
      case 'sync': return '🔄';
      default: return '▸';
    }
  };

  const togglePin = (entryId) => {
    const newPinned = new Set(pinnedEntries);
    if (pinnedEntries.has(entryId)) {
      newPinned.delete(entryId);
    } else {
      newPinned.add(entryId);
    }
    setPinnedEntries(newPinned);
  };

  const toggleExpanded = (entryId) => {
    setExpandedEntry(expandedEntry === entryId ? null : entryId);
  };

  const formatTimestamp = (timestamp) => {
    const date = new Date(timestamp);
    const now = new Date();
    const diffMs = now - date;
    const diffMins = Math.floor(diffMs / 60000);
    
    if (diffMins < 1) return 'now';
    if (diffMins < 60) return `${diffMins}m ago`;
    if (diffMins < 1440) return `${Math.floor(diffMins / 60)}h ago`;
    return date.toLocaleDateString();
  };

  const exportLog = () => {
    const exportData = {
      exported_at: new Date().toISOString(),
      total_entries: filteredEntries.length,
      filters: {
        agent: selectedAgent,
        status: selectedStatus,
        search: searchQuery
      },
      entries: filteredEntries
    };
    
    if (onExport) {
      onExport(exportData);
    } else {
      // Default export as JSON
      const blob = new Blob([JSON.stringify(exportData, null, 2)], {
        type: 'application/json'
      });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `abraham-log-${new Date().toISOString().split('T')[0]}.json`;
      a.click();
      URL.revokeObjectURL(url);
    }
  };

  return (
    <div className="work-log-panel">
      <div className="log-header">
        <h3>Virtualized Work Log</h3>
        <div className="log-controls">
          <div className="filter-controls">
            <select 
              value={selectedAgent} 
              onChange={(e) => setSelectedAgent(e.target.value)}
              className="filter-select"
            >
              <option value="all">All Agents</option>
              {uniqueAgents.map(agent => (
                <option key={agent} value={agent}>{agent}</option>
              ))}
            </select>
            
            <select 
              value={selectedStatus} 
              onChange={(e) => setSelectedStatus(e.target.value)}
              className="filter-select"
            >
              <option value="all">All Status</option>
              {uniqueStatuses.map(status => (
                <option key={status} value={status}>{status}</option>
              ))}
            </select>
            
            <input
              type="text"
              placeholder="Search actions..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="search-input"
            />
          </div>
          
          <button onClick={exportLog} className="export-btn">
            📥 Export
          </button>
        </div>
      </div>

      <div className="log-entries" ref={logRef}>
        {filteredEntries.length === 0 ? (
          <div className="empty-log">
            <p>No log entries match current filters</p>
            <button onClick={() => {
              setSelectedAgent('all');
              setSelectedStatus('all');
              setSearchQuery('');
            }}>
              Clear Filters
            </button>
          </div>
        ) : (
          filteredEntries.map(entry => (
            <div 
              key={entry.id}
              className={`log-entry ${expandedEntry === entry.id ? 'expanded' : ''} ${
                pinnedEntries.has(entry.id) ? 'pinned' : ''
              }`}
            >
              <div className="entry-header" onClick={() => toggleExpanded(entry.id)}>
                <div className="entry-icon">
                  {getActionIcon(entry.action_type)}
                </div>
                
                <div className="entry-main">
                  <div className="entry-title">
                    <span className="action-type">{entry.action_type}</span>
                    <span 
                      className="status-badge"
                      style={{ backgroundColor: getStatusColor(entry.status) }}
                    >
                      {entry.status}
                    </span>
                  </div>
                  
                  <div className="entry-meta">
                    <span className="agent-tag">{entry.agent_id}</span>
                    <span className="timestamp">{formatTimestamp(entry.timestamp)}</span>
                    {entry.run_id && <span className="run-id">#{entry.run_id}</span>}
                  </div>
                  
                  {entry.payload_summary && (
                    <div className="payload-summary">{entry.payload_summary}</div>
                  )}
                </div>
                
                <div className="entry-actions">
                  <button 
                    onClick={(e) => {
                      e.stopPropagation();
                      togglePin(entry.id);
                    }}
                    className={`pin-btn ${pinnedEntries.has(entry.id) ? 'pinned' : ''}`}
                    title={pinnedEntries.has(entry.id) ? 'Unpin' : 'Pin'}
                  >
                    📌
                  </button>
                  
                  <span className="expand-icon">
                    {expandedEntry === entry.id ? '▲' : '▼'}
                  </span>
                </div>
              </div>
              
              {expandedEntry === entry.id && (
                <div className="entry-details">
                  {entry.details && (
                    <div className="details-section">
                      <h4>Details</h4>
                      <pre className="details-content">{entry.details}</pre>
                    </div>
                  )}
                  
                  {entry.diff && (
                    <div className="details-section">
                      <h4>Changes</h4>
                      <pre className="diff-content">{entry.diff}</pre>
                    </div>
                  )}
                  
                  {entry.attestation_hash && (
                    <div className="details-section">
                      <h4>Attestation</h4>
                      <code className="hash-content">{entry.attestation_hash}</code>
                    </div>
                  )}
                  
                  <div className="entry-metadata">
                    <p><strong>Full Timestamp:</strong> {new Date(entry.timestamp).toLocaleString()}</p>
                    {entry.duration_ms && <p><strong>Duration:</strong> {entry.duration_ms}ms</p>}
                    {entry.approval_chain && (
                      <p><strong>Approvals:</strong> {entry.approval_chain.join(' → ')}</p>
                    )}
                  </div>
                </div>
              )}
            </div>
          ))
        )}
      </div>
      
      <div className="log-footer">
        <span className="entry-count">
          {filteredEntries.length} of {entries.length} entries
        </span>
        {pinnedEntries.size > 0 && (
          <span className="pinned-count">
            {pinnedEntries.size} pinned
          </span>
        )}
      </div>
    </div>
  );
}