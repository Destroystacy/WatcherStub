"""
Enterprise Governance API - Bundle Lifecycle Management
Implements /evolve, /merge, /retire_vote, /handoff_vote endpoints
"""

from flask import Blueprint, request, jsonify
import json
import os
import datetime
from pathlib import Path
import uuid

governance_bp = Blueprint('governance', __name__, url_prefix='/api/governance')

# Ensure directories exist
os.makedirs('governance', exist_ok=True)
os.makedirs('governance/bundles', exist_ok=True)
os.makedirs('governance/votes', exist_ok=True)
os.makedirs('governance/lineage', exist_ok=True)

def load_registry():
    """Load the bundle registry"""
    try:
        with open('registry.json', 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        return {"bundles": {}, "lineage": {}, "votes": {}}

def save_registry(registry):
    """Save the bundle registry"""
    with open('registry.json', 'w') as f:
        json.dump(registry, f, indent=2)

def log_governance_event(event_type, data):
    """Log governance events for audit trail"""
    timestamp = datetime.datetime.utcnow().isoformat() + 'Z'
    log_entry = {
        "timestamp": timestamp,
        "event": event_type,
        "data": data
    }
    
    log_file = f"governance/governance_audit_{datetime.date.today().isoformat()}.json"
    logs = []
    
    if os.path.exists(log_file):
        with open(log_file, 'r') as f:
            logs = json.load(f)
    
    logs.append(log_entry)
    
    with open(log_file, 'w') as f:
        json.dump(logs, f, indent=2)
    
    return timestamp

@governance_bp.route('/evolve', methods=['POST'])
def evolve_bundle():
    """Fork Bundle with Upgrade Note"""
    try:
        data = request.get_json()
        required_fields = ['bundle_id', 'upgrade_note', 'author', 'source_macro', 'target_macro']
        
        if not all(field in data for field in required_fields):
            return jsonify({"error": "missing_required_fields", "required": required_fields}), 400
        
        registry = load_registry()
        
        # Validate source bundle exists
        if data['bundle_id'] not in registry.get('bundles', {}):
            return jsonify({"error": "source_bundle_not_found"}), 404
        
        # Generate new bundle ID
        new_bundle_id = f"BNDL-{datetime.date.today().isoformat().replace('-', '')}-{len(registry.get('bundles', {})) + 1:03d}"
        
        # Create new bundle entry
        source_bundle = registry['bundles'][data['bundle_id']]
        new_bundle = {
            "macro": data['target_macro'],
            "status": "pending_attestation",
            "created_at": datetime.datetime.utcnow().isoformat() + 'Z',
            "author": data['author'],
            "lineage": {
                "forked_from": data['source_macro'],
                "parent_bundle": data['bundle_id']
            },
            "upgrade_notes": [data['upgrade_note']],
            "source_data": source_bundle.copy()
        }
        
        # Update registry
        registry['bundles'][new_bundle_id] = new_bundle
        
        # Update lineage tracking
        if 'lineage' not in registry:
            registry['lineage'] = {}
        
        registry['lineage'][new_bundle_id] = {
            "parent": data['bundle_id'],
            "children": [],
            "created_at": datetime.datetime.utcnow().isoformat() + 'Z'
        }
        
        # Add child reference to parent
        if data['bundle_id'] in registry['lineage']:
            registry['lineage'][data['bundle_id']]['children'].append(new_bundle_id)
        
        save_registry(registry)
        
        # Log governance event
        timestamp = log_governance_event('evolve', {
            "new_bundle_id": new_bundle_id,
            "parent_bundle": data['bundle_id'],
            "author": data['author'],
            "upgrade_note": data['upgrade_note']
        })
        
        response = {
            "status": "success",
            "new_bundle_id": new_bundle_id,
            "lineage": {
                "parent": data['bundle_id'],
                "child": new_bundle_id
            },
            "timestamp": timestamp
        }
        
        return jsonify(response)
        
    except Exception as e:
        return jsonify({"error": f"evolve_failed: {str(e)}"}), 500

@governance_bp.route('/merge', methods=['POST'])
def merge_bundles():
    """Resolve Lineage and Conflicts Between Bundles"""
    try:
        data = request.get_json()
        required_fields = ['base_bundle', 'branch_bundle', 'target_bundle', 'author']
        
        if not all(field in data for field in required_fields):
            return jsonify({"error": "missing_required_fields", "required": required_fields}), 400
        
        registry = load_registry()
        
        # Validate bundles exist
        for bundle_id in [data['base_bundle'], data['branch_bundle']]:
            if bundle_id not in registry.get('bundles', {}):
                return jsonify({"error": f"bundle_not_found: {bundle_id}"}), 404
        
        base_bundle = registry['bundles'][data['base_bundle']]
        branch_bundle = registry['bundles'][data['branch_bundle']]
        
        # Detect conflicts (simplified logic)
        conflicts = []
        if base_bundle.get('macro') == branch_bundle.get('macro'):
            conflicts.append({
                "type": "macro_name_conflict",
                "field": "macro",
                "base_value": base_bundle.get('macro'),
                "branch_value": branch_bundle.get('macro')
            })
        
        # Create merged bundle
        merged_bundle = {
            "macro": data.get('merged_macro', base_bundle.get('macro', 'merged_bundle')),
            "status": "pending_attestation" if conflicts else "merged",
            "created_at": datetime.datetime.utcnow().isoformat() + 'Z',
            "author": data['author'],
            "lineage": {
                "parents": [data['base_bundle'], data['branch_bundle']],
                "merge_type": "manual"
            },
            "conflicts": conflicts,
            "merged_data": {
                "base": base_bundle,
                "branch": branch_bundle
            }
        }
        
        if conflicts:
            # Log conflict for voting
            conflict_id = f"cf_{datetime.date.today().isoformat().replace('-', '')}_{len(registry.get('votes', {})) + 1:03d}"
            merged_bundle["conflict_id"] = conflict_id
            
            if 'votes' not in registry:
                registry['votes'] = {}
            
            registry['votes'][conflict_id] = {
                "type": "merge_conflict",
                "bundle_id": data['target_bundle'],
                "conflicts": conflicts,
                "status": "pending",
                "votes": [],
                "created_at": datetime.datetime.utcnow().isoformat() + 'Z'
            }
        
        # Update registry
        registry['bundles'][data['target_bundle']] = merged_bundle
        
        # Update lineage
        if 'lineage' not in registry:
            registry['lineage'] = {}
        
        registry['lineage'][data['target_bundle']] = {
            "parents": [data['base_bundle'], data['branch_bundle']],
            "children": [],
            "merge_type": "manual",
            "created_at": datetime.datetime.utcnow().isoformat() + 'Z'
        }
        
        save_registry(registry)
        
        # Log governance event
        timestamp = log_governance_event('merge', {
            "target_bundle": data['target_bundle'],
            "parents": [data['base_bundle'], data['branch_bundle']],
            "conflicts": len(conflicts),
            "author": data['author']
        })
        
        response = {
            "status": "merged" if not conflicts else "pending_conflict_resolution",
            "target_bundle": data['target_bundle'],
            "conflicts": conflicts,
            "lineage": {
                "parents": [data['base_bundle'], data['branch_bundle']],
                "child": data['target_bundle']
            },
            "timestamp": timestamp
        }
        
        return jsonify(response)
        
    except Exception as e:
        return jsonify({"error": f"merge_failed: {str(e)}"}), 500

@governance_bp.route('/retire_vote', methods=['POST'])
def retire_vote():
    """Deprecate a Bundle via Multi-Agent Consensus"""
    try:
        data = request.get_json()
        required_fields = ['bundle_id', 'reason', 'proposed_by']
        
        if not all(field in data for field in required_fields):
            return jsonify({"error": "missing_required_fields", "required": required_fields}), 400
        
        registry = load_registry()
        
        # Validate bundle exists
        if data['bundle_id'] not in registry.get('bundles', {}):
            return jsonify({"error": "bundle_not_found"}), 404
        
        # Create vote entry
        vote_id = f"retire_{data['bundle_id']}_{datetime.datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
        quorum = data.get('quorum', 3)
        
        if 'votes' not in registry:
            registry['votes'] = {}
        
        vote_entry = {
            "type": "retire_vote",
            "bundle_id": data['bundle_id'],
            "reason": data['reason'],
            "proposed_by": data['proposed_by'],
            "quorum": quorum,
            "status": "pending",
            "votes": [],
            "created_at": datetime.datetime.utcnow().isoformat() + 'Z'
        }
        
        registry['votes'][vote_id] = vote_entry
        save_registry(registry)
        
        # Log governance event
        timestamp = log_governance_event('retire_vote_initiated', {
            "vote_id": vote_id,
            "bundle_id": data['bundle_id'],
            "proposed_by": data['proposed_by'],
            "reason": data['reason']
        })
        
        response = {
            "status": "vote_initiated",
            "vote_id": vote_id,
            "bundle_id": data['bundle_id'],
            "quorum": quorum,
            "timestamp": timestamp
        }
        
        return jsonify(response)
        
    except Exception as e:
        return jsonify({"error": f"retire_vote_failed: {str(e)}"}), 500

@governance_bp.route('/vote/<vote_id>', methods=['POST'])
def cast_vote(vote_id):
    """Cast a vote on a pending governance decision"""
    try:
        data = request.get_json()
        required_fields = ['agent', 'vote', 'reason']
        
        if not all(field in data for field in required_fields):
            return jsonify({"error": "missing_required_fields", "required": required_fields}), 400
        
        if data['vote'] not in ['approve', 'reject', 'abstain']:
            return jsonify({"error": "invalid_vote_value", "valid": ['approve', 'reject', 'abstain']}), 400
        
        registry = load_registry()
        
        # Validate vote exists
        if vote_id not in registry.get('votes', {}):
            return jsonify({"error": "vote_not_found"}), 404
        
        vote_record = registry['votes'][vote_id]
        
        # Check if agent already voted
        existing_vote = next((v for v in vote_record['votes'] if v['agent'] == data['agent']), None)
        if existing_vote:
            return jsonify({"error": "agent_already_voted"}), 400
        
        # Add vote
        vote_entry = {
            "agent": data['agent'],
            "vote": data['vote'],
            "reason": data['reason'],
            "timestamp": datetime.datetime.utcnow().isoformat() + 'Z'
        }
        
        vote_record['votes'].append(vote_entry)
        
        # Check if quorum reached
        approve_votes = sum(1 for v in vote_record['votes'] if v['vote'] == 'approve')
        quorum = vote_record.get('quorum', 3)
        
        if approve_votes >= quorum:
            vote_record['status'] = 'approved'
            
            # If retire vote, update bundle status
            if vote_record['type'] == 'retire_vote':
                bundle_id = vote_record['bundle_id']
                if bundle_id in registry['bundles']:
                    registry['bundles'][bundle_id]['status'] = 'retired'
                    registry['bundles'][bundle_id]['retired_at'] = datetime.datetime.utcnow().isoformat() + 'Z'
        
        save_registry(registry)
        
        # Log governance event
        timestamp = log_governance_event('vote_cast', {
            "vote_id": vote_id,
            "agent": data['agent'],
            "vote": data['vote'],
            "reason": data['reason'],
            "status": vote_record['status']
        })
        
        response = {
            "status": vote_record['status'],
            "vote_id": vote_id,
            "votes": {
                "approve": sum(1 for v in vote_record['votes'] if v['vote'] == 'approve'),
                "reject": sum(1 for v in vote_record['votes'] if v['vote'] == 'reject'),
                "abstain": sum(1 for v in vote_record['votes'] if v['vote'] == 'abstain')
            },
            "quorum_met": approve_votes >= quorum,
            "timestamp": timestamp
        }
        
        return jsonify(response)
        
    except Exception as e:
        return jsonify({"error": f"vote_cast_failed: {str(e)}"}), 500

@governance_bp.route('/status', methods=['GET'])
def governance_status():
    """Get governance system status and pending votes"""
    try:
        registry = load_registry()
        
        bundles = registry.get('bundles', {})
        votes = registry.get('votes', {})
        lineage = registry.get('lineage', {})
        
        # Count bundle statuses
        status_counts = {}
        for bundle in bundles.values():
            status = bundle.get('status', 'unknown')
            status_counts[status] = status_counts.get(status, 0) + 1
        
        # Get pending votes
        pending_votes = {k: v for k, v in votes.items() if v.get('status') == 'pending'}
        
        # Get recent governance events
        today = datetime.date.today().isoformat()
        log_file = f"governance/governance_audit_{today}.json"
        recent_events = []
        
        if os.path.exists(log_file):
            with open(log_file, 'r') as f:
                events = json.load(f)
                recent_events = events[-10:]  # Last 10 events
        
        response = {
            "timestamp": datetime.datetime.utcnow().isoformat() + 'Z',
            "bundles": {
                "total": len(bundles),
                "status_breakdown": status_counts
            },
            "votes": {
                "total": len(votes),
                "pending": len(pending_votes),
                "pending_votes": list(pending_votes.keys())
            },
            "lineage": {
                "total_relationships": len(lineage)
            },
            "recent_events": recent_events
        }
        
        return jsonify(response)
        
    except Exception as e:
        return jsonify({"error": f"status_failed: {str(e)}"}), 500

@governance_bp.route('/bundles', methods=['GET'])
def list_bundles():
    """List all bundles with lineage information"""
    try:
        registry = load_registry()
        bundles = registry.get('bundles', {})
        lineage = registry.get('lineage', {})
        
        # Enhance bundles with lineage info
        enhanced_bundles = {}
        for bundle_id, bundle_data in bundles.items():
            enhanced_bundle = bundle_data.copy()
            
            if bundle_id in lineage:
                enhanced_bundle['lineage_info'] = lineage[bundle_id]
            
            enhanced_bundles[bundle_id] = enhanced_bundle
        
        response = {
            "timestamp": datetime.datetime.utcnow().isoformat() + 'Z',
            "total": len(enhanced_bundles),
            "bundles": enhanced_bundles
        }
        
        return jsonify(response)
        
    except Exception as e:
        return jsonify({"error": f"list_bundles_failed: {str(e)}"}), 500