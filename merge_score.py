#!/usr/bin/env python3
"""
Merge conflict scoring system for Abraham evolution proposals.

Analyzes proposed changes and calculates a risk score (0-1) where:
- 1.0 = safe to merge (no conflicts)
- 0.0 = high conflict risk

Exit codes:
  0 -> safe to merge (score >= threshold)
  2 -> risky (score < threshold)
  1 -> error
"""

import argparse
import json
import sys
import os
from pathlib import Path
from typing import Dict, List, Tuple, Optional
import difflib
import re

DEFAULT_THRESHOLD = 0.55

def read_text_safe(path: Path) -> str:
    """Safely read text file with fallback encoding."""
    try:
        return path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return ""

def calculate_file_similarity(current_content: str, proposed_content: str) -> float:
    """Calculate similarity between current and proposed file content."""
    if not current_content and not proposed_content:
        return 1.0
    
    if not current_content or not proposed_content:
        return 0.0
    
    # Use difflib to calculate similarity ratio
    similarity = difflib.SequenceMatcher(None, current_content, proposed_content).ratio()
    return similarity

def analyze_structural_conflicts(current_content: str, proposed_content: str) -> float:
    """Analyze structural conflicts in code."""
    if not current_content or not proposed_content:
        return 0.5
    
    # Check for import conflicts
    current_imports = re.findall(r'^(?:from|import)\s+(\S+)', current_content, re.MULTILINE)
    proposed_imports = re.findall(r'^(?:from|import)\s+(\S+)', proposed_content, re.MULTILINE)
    
    import_conflicts = len(set(current_imports) - set(proposed_imports))
    import_score = max(0.0, 1.0 - (import_conflicts * 0.1))
    
    # Check for function/class definition conflicts
    current_defs = re.findall(r'^(?:def|class)\s+(\w+)', current_content, re.MULTILINE)
    proposed_defs = re.findall(r'^(?:def|class)\s+(\w+)', proposed_content, re.MULTILINE)
    
    def_conflicts = len(set(current_defs) & set(proposed_defs))
    def_score = max(0.0, 1.0 - (def_conflicts * 0.2))
    
    # Check for significant whitespace changes
    current_lines = current_content.split('\n')
    proposed_lines = proposed_content.split('\n')
    
    line_diff = abs(len(current_lines) - len(proposed_lines))
    line_score = max(0.0, 1.0 - (line_diff * 0.01))
    
    # Weighted average
    return (import_score * 0.3) + (def_score * 0.5) + (line_score * 0.2)

def score_file_conflict(current_path: Path, proposed_path: Path) -> float:
    """Score conflict risk for a single file."""
    current_content = read_text_safe(current_path) if current_path.exists() else ""
    proposed_content = read_text_safe(proposed_path) if proposed_path.exists() else ""
    
    # Basic similarity score
    similarity = calculate_file_similarity(current_content, proposed_content)
    
    # Structural analysis for code files
    if current_path.suffix in {'.py', '.js', '.ts', '.java', '.cpp', '.c', '.h'}:
        structural_score = analyze_structural_conflicts(current_content, proposed_content)
        # Weight structural analysis more heavily for code
        return (similarity * 0.4) + (structural_score * 0.6)
    else:
        # For non-code files, rely mainly on similarity
        return similarity

def analyze_proposal(proposal_path: Path) -> Dict:
    """Analyze a proposal file and calculate merge score."""
    try:
        proposal_data = json.loads(proposal_path.read_text())
    except Exception as e:
        return {
            "error": f"Failed to parse proposal: {e}",
            "score": 0.0
        }
    
    files_touched = proposal_data.get("files_touched", [])
    changes = proposal_data.get("changes", [])
    
    if not files_touched and not changes:
        return {
            "error": "No files or changes specified in proposal",
            "score": 0.0
        }
    
    scores = []
    conflict_details = []
    
    # Analyze each file that would be modified
    for file_path in files_touched:
        current_path = Path(file_path)
        
        # For now, assume proposed content is in the proposal
        # In a real implementation, this would come from the diff
        if current_path.exists():
            # File exists, check for conflicts
            file_score = 0.8  # Default moderate score for existing files
            
            # Look for specific conflict indicators
            if any(change.get("file") == file_path for change in changes):
                # File has explicit changes
                file_score = 0.6
            
            # Check file extension for risk assessment
            if current_path.suffix in {'.py', '.js', '.json'}:
                # Code/config files are riskier
                file_score *= 0.9
            elif current_path.suffix in {'.md', '.txt'}:
                # Documentation is safer
                file_score *= 1.1
            
            scores.append(min(1.0, file_score))
            conflict_details.append({
                "file": file_path,
                "score": file_score,
                "exists": True,
                "type": current_path.suffix
            })
        else:
            # New file, lower risk
            scores.append(0.9)
            conflict_details.append({
                "file": file_path,
                "score": 0.9,
                "exists": False,
                "type": Path(file_path).suffix
            })
    
    # Calculate overall score
    if scores:
        overall_score = sum(scores) / len(scores)
    else:
        overall_score = 0.5  # Neutral score for unclear proposals
    
    # Apply penalties for high-risk patterns
    proposal_text = json.dumps(proposal_data, indent=2).lower()
    
    risk_patterns = [
        ("delete", -0.2),
        ("remove", -0.1),
        ("core/", -0.1),
        ("server/", -0.05),
        ("database", -0.1),
        ("security", -0.15),
        ("auth", -0.1)
    ]
    
    for pattern, penalty in risk_patterns:
        if pattern in proposal_text:
            overall_score += penalty
    
    # Apply bonuses for safe patterns
    safe_patterns = [
        ("test", 0.1),
        ("doc", 0.05),
        ("readme", 0.05),
        ("comment", 0.02)
    ]
    
    for pattern, bonus in safe_patterns:
        if pattern in proposal_text:
            overall_score += bonus
    
    # Clamp score to [0, 1]
    overall_score = max(0.0, min(1.0, overall_score))
    
    return {
        "score": overall_score,
        "files_analyzed": len(files_touched),
        "conflict_details": conflict_details,
        "risk_factors": [p for p, _ in risk_patterns if p in proposal_text],
        "safe_factors": [p for p, _ in safe_patterns if p in proposal_text]
    }

def main():
    parser = argparse.ArgumentParser(description="Merge conflict scoring for Abraham proposals")
    parser.add_argument("proposal", help="Path to proposal file")
    parser.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD,
                       help=f"Conflict threshold (default: {DEFAULT_THRESHOLD})")
    parser.add_argument("--verbose", "-v", action="store_true",
                       help="Verbose output")
    parser.add_argument("--json", action="store_true",
                       help="Output results as JSON")
    
    args = parser.parse_args()
    
    proposal_path = Path(args.proposal)
    if not proposal_path.exists():
        print(f"Error: Proposal file not found: {proposal_path}", file=sys.stderr)
        return 1
    
    # Analyze the proposal
    result = analyze_proposal(proposal_path)
    
    if "error" in result:
        print(f"Error: {result['error']}", file=sys.stderr)
        return 1
    
    score = result["score"]
    safe_to_merge = score >= args.threshold
    
    if args.json:
        output = {
            "score": score,
            "threshold": args.threshold,
            "safe_to_merge": safe_to_merge,
            "analysis": result
        }
        print(json.dumps(output, indent=2))
    else:
        print(f"Merge Score: {score:.3f}")
        print(f"Threshold: {args.threshold}")
        print(f"Safe to Merge: {'YES' if safe_to_merge else 'NO'}")
        
        if args.verbose:
            print(f"\nAnalysis Details:")
            print(f"  Files Analyzed: {result['files_analyzed']}")
            
            if result.get('risk_factors'):
                print(f"  Risk Factors: {', '.join(result['risk_factors'])}")
            
            if result.get('safe_factors'):
                print(f"  Safe Factors: {', '.join(result['safe_factors'])}")
            
            if result.get('conflict_details'):
                print(f"\nFile Details:")
                for detail in result['conflict_details']:
                    status = "exists" if detail['exists'] else "new"
                    print(f"    {detail['file']}: {detail['score']:.3f} ({status})")
    
    # Exit with appropriate code
    return 0 if safe_to_merge else 2

if __name__ == "__main__":
    sys.exit(main())