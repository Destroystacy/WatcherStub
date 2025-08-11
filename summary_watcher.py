# ================================================
# Module: summary_watcher
# Purpose: Trigger summary generation after chain run
# Version: 0.1
# Created: 2025-08-11T05:45Z
# Validation: PENDING
# Registry-ID: REG-SUMMARY-WATCHER-001
# ================================================

"""
This module watches for chain completion and triggers
markdown summary generation automatically.
"""

import os
import json
import datetime
from chain_summary import generate_summary

# Replit prompt: define paths (using local paths for compatibility)
report_path = "./chain_logs/chain_report_log.txt"
summary_path = "./chain_logs/chain_summary.md"

def parse_report():
    if not os.path.exists(report_path):
        print("No chain report found.")
        return []

    results = []
    with open(report_path, "r") as f:
        lines = f.readlines()
        for line in lines:
            try:
                ts_part, rest = line.strip().split("] Module: ")
                timestamp = ts_part.strip("[")
                module_name, result_part = rest.split(" | Result: ")
                results.append((module_name.strip(), result_part.strip(), timestamp))
            except Exception as e:
                print(f"Error parsing line: {line.strip()} — {e}")
    return results

def run_summary_trigger():
    print("Watcher triggered: generating chain summary…")
    results = parse_report()
    if results:
        generate_summary("AutoChainRun", results)
        print(f"Auto-summary generated with {len(results)} module results")
    else:
        print("No results found for summary generation")

def main():
    print("[summary_watcher] Summary watcher triggered.")
    run_summary_trigger()
    return {"status": "summary_generated", "auto_triggered": True}

# Example usage
if __name__ == "__main__":
    run_summary_trigger()