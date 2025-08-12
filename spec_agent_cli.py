#!/usr/bin/env python3
"""
Spec Agent CLI - Apply evolution proposals to the Abraham system.

This script reads proposal files and applies the specified changes,
integrating with the existing spec mutator system.
"""

import argparse
import json
import sys
import os
from pathlib import Path
from typing import Dict, List, Any, Optional
import shutil
import datetime

def apply_file_changes(file_path: str, changes: List[Dict[str, Any]]) -> bool:
    """Apply changes to a specific file."""
    target_path = Path(file_path)
    
    try:
        # Backup original file
        if target_path.exists():
            backup_path = target_path.with_suffix(target_path.suffix + '.backup')
            shutil.copy2(target_path, backup_path)
        
        # Read current content
        current_content = ""
        if target_path.exists():
            current_content = target_path.read_text(encoding='utf-8')
        
        # Apply each change
        modified_content = current_content
        
        for change in changes:
            change_type = change.get('type', 'replace')
            
            if change_type == 'replace':
                old_text = change.get('old_text', '')
                new_text = change.get('new_text', '')
                
                if old_text in modified_content:
                    modified_content = modified_content.replace(old_text, new_text)
                else:
                    print(f"Warning: Could not find text to replace in {file_path}")
                    return False
            
            elif change_type == 'append':
                append_text = change.get('text', '')
                modified_content += '\n' + append_text
            
            elif change_type == 'prepend':
                prepend_text = change.get('text', '')
                modified_content = prepend_text + '\n' + modified_content
            
            elif change_type == 'create':
                content = change.get('content', '')
                modified_content = content
        
        # Write modified content
        target_path.parent.mkdir(parents=True, exist_ok=True)
        target_path.write_text(modified_content, encoding='utf-8')
        
        print(f"Applied changes to: {file_path}")
        return True
        
    except Exception as e:
        print(f"Error applying changes to {file_path}: {e}")
        return False

def apply_proposal(proposal_path: Path, dry_run: bool = False) -> bool:
    """Apply a proposal file."""
    try:
        proposal_data = json.loads(proposal_path.read_text())
    except Exception as e:
        print(f"Error reading proposal {proposal_path}: {e}")
        return False
    
    print(f"Applying proposal: {proposal_path}")
    print(f"Description: {proposal_data.get('notes', 'No description')}")
    
    if dry_run:
        print("DRY RUN MODE - No changes will be applied")
    
    # Get files and changes
    files_touched = proposal_data.get('files_touched', [])
    changes_by_file = {}
    
    # Group changes by file
    for change in proposal_data.get('changes', []):
        file_path = change.get('file')
        if file_path:
            if file_path not in changes_by_file:
                changes_by_file[file_path] = []
            changes_by_file[file_path].append(change)
    
    # Apply changes to each file
    success = True
    applied_files = []
    
    for file_path in files_touched:
        if file_path in changes_by_file:
            if not dry_run:
                if apply_file_changes(file_path, changes_by_file[file_path]):
                    applied_files.append(file_path)
                else:
                    success = False
            else:
                print(f"Would apply changes to: {file_path}")
                applied_files.append(file_path)
    
    # Handle any remaining changes not in files_touched
    for file_path, changes in changes_by_file.items():
        if file_path not in files_touched:
            if not dry_run:
                if apply_file_changes(file_path, changes):
                    applied_files.append(file_path)
                else:
                    success = False
            else:
                print(f"Would apply changes to: {file_path}")
                applied_files.append(file_path)
    
    if success:
        print(f"Successfully applied proposal to {len(applied_files)} files")
        
        # Log the application
        log_application(proposal_path, applied_files, dry_run)
    else:
        print(f"Failed to apply some changes from proposal")
    
    return success

def log_application(proposal_path: Path, applied_files: List[str], dry_run: bool):
    """Log the application of a proposal."""
    log_dir = Path("logs/spec_agent_applications")
    log_dir.mkdir(parents=True, exist_ok=True)
    
    log_entry = {
        "timestamp": datetime.datetime.utcnow().isoformat() + "Z",
        "proposal": str(proposal_path),
        "applied_files": applied_files,
        "dry_run": dry_run,
        "status": "success"
    }
    
    log_file = log_dir / f"application_{datetime.datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json"
    log_file.write_text(json.dumps(log_entry, indent=2))

def integrate_with_spec_mutator(proposal_path: Path) -> bool:
    """Integrate with existing spec mutator system if available."""
    try:
        # Check if spec_mutator exists and has apply function
        spec_mutator_path = Path("spec_mutator.py")
        if spec_mutator_path.exists():
            import importlib.util
            import sys
            
            spec = importlib.util.spec_from_file_location("spec_mutator", spec_mutator_path)
            if spec and spec.loader:
                spec_mutator = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(spec_mutator)
                
                if hasattr(spec_mutator, 'apply_proposal'):
                    print("Using existing spec_mutator.apply_proposal()")
                    return spec_mutator.apply_proposal(str(proposal_path))
    except Exception as e:
        print(f"Could not integrate with spec_mutator: {e}")
    
    return False

def main():
    parser = argparse.ArgumentParser(description="Apply Abraham evolution proposals")
    parser.add_argument("--proposal", required=True, help="Path to proposal file")
    parser.add_argument("--apply", action="store_true", help="Apply changes (required)")
    parser.add_argument("--dry-run", action="store_true", help="Show what would be done")
    parser.add_argument("--use-spec-mutator", action="store_true", 
                       help="Try to use existing spec_mutator if available")
    
    args = parser.parse_args()
    
    if not args.apply and not args.dry_run:
        print("Error: Must specify either --apply or --dry-run")
        return 1
    
    proposal_path = Path(args.proposal)
    if not proposal_path.exists():
        print(f"Error: Proposal file not found: {proposal_path}")
        return 1
    
    # Try spec_mutator integration first if requested
    if args.use_spec_mutator:
        if integrate_with_spec_mutator(proposal_path):
            print("Successfully applied via spec_mutator")
            return 0
        else:
            print("spec_mutator integration failed, falling back to built-in apply")
    
    # Apply the proposal
    dry_run = args.dry_run or not args.apply
    success = apply_proposal(proposal_path, dry_run=dry_run)
    
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())