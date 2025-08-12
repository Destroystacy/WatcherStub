#!/usr/bin/env python3
"""
CI Trigger for Abraham Evolution System

Validates proposals through multiple checks:
- Merge conflict scoring
- Basic syntax validation
- Security checks
- Governance compliance
"""

import argparse
import json
import sys
import subprocess
from pathlib import Path
from typing import Dict, List, Tuple

def run_command(cmd: List[str]) -> Tuple[int, str]:
    """Run command and return exit code and output."""
    try:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        out, _ = proc.communicate()
        return proc.returncode, out or ""
    except Exception as e:
        return 1, f"Command execution failed: {e}"

def validate_syntax(file_path: str) -> Tuple[bool, str]:
    """Validate Python syntax for .py files."""
    if not file_path.endswith('.py'):
        return True, "Non-Python file, skipping syntax check"
    
    path = Path(file_path)
    if not path.exists():
        return True, "File does not exist yet (new file)"
    
    try:
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        compile(content, file_path, 'exec')
        return True, "Syntax valid"
    except SyntaxError as e:
        return False, f"Syntax error: {e}"
    except Exception as e:
        return False, f"Validation error: {e}"

def security_check(proposal_data: Dict) -> Tuple[bool, str]:
    """Perform basic security checks on proposal."""
    risky_patterns = [
        'os.system(',
        'subprocess.call(',
        'eval(',
        'exec(',
        '__import__',
        'open(',
        'file(',
    ]
    
    # Check proposal content
    proposal_text = json.dumps(proposal_data).lower()
    
    for pattern in risky_patterns:
        if pattern in proposal_text:
            return False, f"Potentially risky pattern detected: {pattern}"
    
    # Check for dangerous file modifications
    files_touched = proposal_data.get('files_touched', [])
    sensitive_files = [
        'passwd',
        'shadow',
        'sudoers',
        'ssh_config',
        'authorized_keys'
    ]
    
    for file_path in files_touched:
        for sensitive in sensitive_files:
            if sensitive in file_path.lower():
                return False, f"Attempt to modify sensitive file: {file_path}"
    
    return True, "Security check passed"

def governance_check(proposal_data: Dict) -> Tuple[bool, str]:
    """Check governance compliance."""
    required_fields = ['notes', 'files_touched']
    
    for field in required_fields:
        if field not in proposal_data:
            return False, f"Missing required field: {field}"
    
    # Check for reasonable description
    notes = proposal_data.get('notes', '')
    if len(notes.strip()) < 10:
        return False, "Proposal notes too short (minimum 10 characters)"
    
    # Check file count limit
    files_touched = proposal_data.get('files_touched', [])
    if len(files_touched) > 20:
        return False, f"Too many files touched ({len(files_touched)}), maximum 20"
    
    return True, "Governance check passed"

def run_merge_score(proposal_path: Path) -> Tuple[bool, float, str]:
    """Run merge score check."""
    merge_score_path = Path(__file__).parent.parent / "merge_score.py"
    
    if not merge_score_path.exists():
        return True, 1.0, "merge_score.py not found, skipping"
    
    code, output = run_command([sys.executable, str(merge_score_path), str(proposal_path)])
    
    # Parse score from output
    score = 0.5  # Default
    for line in output.split('\n'):
        if 'Merge Score:' in line:
            try:
                score = float(line.split(':')[1].strip())
            except:
                pass
    
    success = code == 0
    return success, score, output

def validate_proposal(proposal_path: Path) -> Tuple[bool, Dict]:
    """Validate a proposal through all checks."""
    try:
        proposal_data = json.loads(proposal_path.read_text())
    except Exception as e:
        return False, {"error": f"Failed to parse proposal: {e}"}
    
    results = {
        "proposal_path": str(proposal_path),
        "checks": {}
    }
    
    overall_success = True
    
    # 1. Governance check
    gov_success, gov_msg = governance_check(proposal_data)
    results["checks"]["governance"] = {"passed": gov_success, "message": gov_msg}
    if not gov_success:
        overall_success = False
    
    # 2. Security check
    sec_success, sec_msg = security_check(proposal_data)
    results["checks"]["security"] = {"passed": sec_success, "message": sec_msg}
    if not sec_success:
        overall_success = False
    
    # 3. Syntax validation for touched files
    syntax_results = []
    for file_path in proposal_data.get('files_touched', []):
        syn_success, syn_msg = validate_syntax(file_path)
        syntax_results.append({
            "file": file_path,
            "passed": syn_success,
            "message": syn_msg
        })
        if not syn_success:
            overall_success = False
    
    results["checks"]["syntax"] = {
        "passed": all(r["passed"] for r in syntax_results),
        "files": syntax_results
    }
    
    # 4. Merge score check
    merge_success, merge_score, merge_output = run_merge_score(proposal_path)
    results["checks"]["merge_score"] = {
        "passed": merge_success,
        "score": merge_score,
        "output": merge_output
    }
    if not merge_success:
        overall_success = False
    
    results["overall_passed"] = overall_success
    return overall_success, results

def main():
    parser = argparse.ArgumentParser(description="CI validation for Abraham proposals")
    parser.add_argument("--proposal", required=True, help="Path to proposal file")
    parser.add_argument("--json", action="store_true", help="Output results as JSON")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    
    args = parser.parse_args()
    
    proposal_path = Path(args.proposal)
    if not proposal_path.exists():
        print(f"Error: Proposal file not found: {proposal_path}", file=sys.stderr)
        return 1
    
    success, results = validate_proposal(proposal_path)
    
    if args.json:
        print(json.dumps(results, indent=2))
    else:
        print(f"CI Validation Results for: {proposal_path}")
        print(f"Overall Status: {'PASSED' if success else 'FAILED'}")
        print()
        
        for check_name, check_results in results["checks"].items():
            status = "PASS" if check_results["passed"] else "FAIL"
            print(f"{check_name.upper()}: {status}")
            
            if args.verbose or not check_results["passed"]:
                if "message" in check_results:
                    print(f"  {check_results['message']}")
                
                if "files" in check_results:
                    for file_result in check_results["files"]:
                        file_status = "PASS" if file_result["passed"] else "FAIL"
                        print(f"  {file_result['file']}: {file_status}")
                        if args.verbose or not file_result["passed"]:
                            print(f"    {file_result['message']}")
                
                if "score" in check_results:
                    print(f"  Score: {check_results['score']:.3f}")
            
            print()
    
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())