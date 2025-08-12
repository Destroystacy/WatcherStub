# Abraham Evolution System Makefile
# Cross-platform automation for Windows, Linux, and macOS

PYTHON := python
SHELL := /bin/bash

# Directories
SPEC_AGENT_DIR := spec_agent
CI_DIR := ci
CHECKPOINTS_DIR := checkpoints
LOGS_DIR := logs
SPEC_MUTATIONS_DIR := spec_mutations

# Files
EVOLUTION_LOOP := $(SPEC_AGENT_DIR)/loop.py
MERGE_SCORE := merge_score.py
CI_TRIGGER := $(CI_DIR)/trigger.py
SPEC_CLI := spec_agent_cli.py

.PHONY: help setup clean test evolve-loop evolve-once status

help:
	@echo "Abraham Evolution System"
	@echo "========================"
	@echo ""
	@echo "Available targets:"
	@echo "  setup        - Set up directories and dependencies"
	@echo "  evolve-loop  - Start continuous evolution loop"
	@echo "  evolve-once  - Run one evolution cycle"
	@echo "  generate     - Generate evolution proposals"
	@echo "  status       - Show system status"
	@echo "  test-merge   - Test merge scoring system"
	@echo "  test-ci      - Test CI validation system"
	@echo "  clean        - Clean up temporary files"
	@echo "  registry     - Display current agent registry"

setup:
	@echo "Setting up Abraham evolution system..."
	@$(PYTHON) -c "from pathlib import Path; [Path(d).mkdir(parents=True, exist_ok=True) for d in ['$(SPEC_AGENT_DIR)', '$(CI_DIR)', '$(CHECKPOINTS_DIR)', '$(LOGS_DIR)', '$(SPEC_MUTATIONS_DIR)']]"
	@echo "Directories created successfully"
	@echo "Testing Python dependencies..."
	@$(PYTHON) -c "import json, pathlib, subprocess, datetime, difflib, re, argparse" && echo "All required modules available"

evolve-loop: setup
	@echo "Starting Abraham continuous evolution loop..."
	@echo "Press Ctrl+C to stop"
	@$(PYTHON) $(EVOLUTION_LOOP) --generate

evolve-once: setup
	@echo "Running single evolution cycle..."
	@$(PYTHON) $(EVOLUTION_LOOP) --once --generate

generate: setup
	@echo "Generating evolution proposals..."
	@$(PYTHON) -c "from pathlib import Path; import json, datetime; ts=datetime.datetime.utcnow().strftime('%Y%m%d_%H%M%S'); p=Path('$(SPEC_MUTATIONS_DIR)/manual_proposal_'+ts+'.json'); p.write_text(json.dumps({'notes': 'Manual test proposal', 'files_touched': [], 'changes': [], 'agent_id': 'manual'}, indent=2)); print(f'Created: {p}')"

status:
	@echo "Abraham Evolution System Status"
	@echo "==============================="
	@echo ""
	@echo "System Components:"
	@if [ -f "$(EVOLUTION_LOOP)" ]; then echo "  ✓ Evolution Loop"; else echo "  ✗ Evolution Loop (missing)"; fi
	@if [ -f "$(MERGE_SCORE)" ]; then echo "  ✓ Merge Scoring"; else echo "  ✗ Merge Scoring (missing)"; fi
	@if [ -f "$(CI_TRIGGER)" ]; then echo "  ✓ CI Validation"; else echo "  ✗ CI Validation (missing)"; fi
	@if [ -f "$(SPEC_CLI)" ]; then echo "  ✓ Spec Agent CLI"; else echo "  ✗ Spec Agent CLI (missing)"; fi
	@echo ""
	@echo "Directories:"
	@echo "  Checkpoints: $$(find $(CHECKPOINTS_DIR) -name '*.json' 2>/dev/null | wc -l) files"
	@echo "  Proposals: $$(find $(SPEC_MUTATIONS_DIR) -name '*.json' 2>/dev/null | wc -l) files"
	@echo "  Logs: $$(find $(LOGS_DIR) -type f 2>/dev/null | wc -l) files"
	@echo ""
	@if [ -f "registry.json" ]; then \
		echo "Registry Status:"; \
		$(PYTHON) -c "import json; r=json.load(open('registry.json')); print(f'  Agents: {len(r.get(\"agents\", {}))}'); print(f'  Lineage Entries: {len(r.get(\"lineage\", []))}')"; \
	else \
		echo "Registry: Not initialized"; \
	fi

test-merge:
	@echo "Testing merge scoring system..."
	@if [ ! -f "$(MERGE_SCORE)" ]; then echo "Error: merge_score.py not found"; exit 1; fi
	@echo "Creating test proposal..."
	@$(PYTHON) -c "import json; p={'notes': 'Test merge scoring', 'files_touched': ['test_file.py'], 'changes': []}; open('test_proposal.json', 'w').write(json.dumps(p, indent=2))"
	@$(PYTHON) $(MERGE_SCORE) test_proposal.json --verbose
	@rm -f test_proposal.json
	@echo "Merge scoring test completed"

test-ci:
	@echo "Testing CI validation system..."
	@if [ ! -f "$(CI_TRIGGER)" ]; then echo "Error: ci/trigger.py not found"; exit 1; fi
	@echo "Creating test proposal..."
	@$(PYTHON) -c "import json; p={'notes': 'Test CI validation with proper description', 'files_touched': ['test_file.py'], 'changes': []}; open('test_proposal.json', 'w').write(json.dumps(p, indent=2))"
	@$(PYTHON) $(CI_TRIGGER) --proposal test_proposal.json --verbose
	@rm -f test_proposal.json
	@echo "CI validation test completed"

registry:
	@echo "Current Agent Registry"
	@echo "====================="
	@if [ -f "registry.json" ]; then \
		$(PYTHON) -c "import json; r=json.load(open('registry.json')); print(json.dumps(r, indent=2))"; \
	else \
		echo "Registry not found. Run 'make evolve-once' to initialize."; \
	fi

clean:
	@echo "Cleaning up temporary files..."
	@rm -f test_proposal.json
	@rm -f .cache_evolve_loop
	@rm -f *.backup
	@find . -name "__pycache__" -type d -exec rm -rf {} + 2>/dev/null || true
	@find . -name "*.pyc" -delete 2>/dev/null || true
	@echo "Cleanup completed"

# Development targets
dev-loop: setup
	@echo "Starting development evolution loop (5 second intervals)..."
	@$(PYTHON) $(EVOLUTION_LOOP) --interval 5 --generate

watch-proposals:
	@echo "Watching for new proposals..."
	@while true; do \
		if [ -d "$(SPEC_MUTATIONS_DIR)" ]; then \
			find $(SPEC_MUTATIONS_DIR) -name "*.json" -newer .last_check 2>/dev/null || true; \
		fi; \
		touch .last_check; \
		sleep 2; \
	done

# System health check
health-check:
	@echo "Abraham System Health Check"
	@echo "=========================="
	@echo ""
	@echo "Core System:"
	@$(PYTHON) -c "import sys; print(f'  Python: {sys.version.split()[0]}')"
	@echo ""
	@echo "Component Status:"
	@for component in "$(EVOLUTION_LOOP)" "$(MERGE_SCORE)" "$(CI_TRIGGER)" "$(SPEC_CLI)"; do \
		if [ -f "$$component" ]; then \
			echo "  ✓ $$component"; \
		else \
			echo "  ✗ $$component (missing)"; \
		fi; \
	done
	@echo ""
	@echo "Directory Structure:"
	@for dir in "$(SPEC_AGENT_DIR)" "$(CI_DIR)" "$(CHECKPOINTS_DIR)" "$(LOGS_DIR)" "$(SPEC_MUTATIONS_DIR)"; do \
		if [ -d "$$dir" ]; then \
			echo "  ✓ $$dir/"; \
		else \
			echo "  ✗ $$dir/ (missing)"; \
		fi; \
	done

# Install/Update Abraham
install:
	@echo "Installing Abraham Evolution System..."
	@$(MAKE) setup
	@echo ""
	@echo "Installation completed successfully!"
	@echo ""
	@echo "Quick start:"
	@echo "  make evolve-once    # Run one evolution cycle"
	@echo "  make evolve-loop    # Start continuous evolution"
	@echo "  make status         # Check system status"

update:
	@echo "Updating Abraham Evolution System..."
	@$(MAKE) clean
	@$(MAKE) setup
	@echo "Update completed"