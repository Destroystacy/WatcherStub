"""
Core orchestrator for managing multiple agents and their lifecycle.
Handles agent coordination, lineage tracking, and execution orchestration.
"""

import json
import time
from typing import Dict, List, Any, Optional
from datetime import datetime
from pathlib import Path

from .logger import ComplianceLogger
from .registry import RegistryManager
from utils.rollback import RollbackManager
from agents.base_agent import BaseAgent
from agents.patch_agent import PatchAgent
from agents.sync_agent import SyncAgent
from agents.validation_agent import ValidationAgent

class AgentOrchestrator:
    """
    Main orchestrator that manages agent lifecycle, execution, and compliance tracking.
    """
    
    def __init__(self, config: Dict[str, Any], logger: ComplianceLogger):
        """Initialize the orchestrator with configuration and logger."""
        self.config = config
        self.logger = logger
        self.registry = RegistryManager(config.get("registry", {}), logger)
        self.rollback_manager = RollbackManager(logger)
        
        # Agent management
        self.agents: Dict[str, BaseAgent] = {}
        self.agent_states: Dict[str, Dict] = {}
        self.execution_history: List[Dict] = []
        
        # Execution control
        self.dry_run_mode = config.get("execution_mode", "live") == "dry_run"
        self.max_execution_time = config.get("orchestrator", {}).get("max_execution_time", 300)
        
        self._initialize_agents()
        
    def _initialize_agents(self):
        """Initialize all configured agents."""
        agent_configs = self.config.get("agents", {})
        
        # Initialize each agent type
        for agent_name, agent_config in agent_configs.items():
            if not agent_config.get("enabled", True):
                continue
                
            try:
                agent = self._create_agent(agent_name, agent_config)
                if agent:
                    self.agents[agent_name] = agent
                    self.agent_states[agent_name] = {
                        "status": "initialized",
                        "last_execution": None,
                        "execution_count": 0,
                        "last_error": None
                    }
                    
                    self.logger.log_event("AGENT_INITIALIZED", {
                        "agent_name": agent_name,
                        "agent_type": agent.__class__.__name__,
                        "config": agent_config
                    })
                    
            except Exception as e:
                self.logger.log_event("AGENT_INIT_FAILED", {
                    "agent_name": agent_name,
                    "error": str(e)
                })
    
    def _create_agent(self, name: str, config: Dict) -> Optional[BaseAgent]:
        """Factory method to create agents based on configuration."""
        agent_type = config.get("type", name)
        
        if agent_type == "patch":
            return PatchAgent(name, config, self.logger)
        elif agent_type == "sync":
            return SyncAgent(name, config, self.logger)
        elif agent_type == "validation":
            return ValidationAgent(name, config, self.logger)
        else:
            self.logger.log_event("UNKNOWN_AGENT_TYPE", {
                "agent_name": name,
                "agent_type": agent_type
            })
            return None
    
    def execute_check_cycle(self) -> bool:
        """
        Main execution cycle that coordinates all agents.
        Returns True if any trigger conditions are met.
        """
        execution_id = f"exec_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        start_time = datetime.now()
        
        self.logger.log_event("EXECUTION_CYCLE_START", {
            "execution_id": execution_id,
            "dry_run": self.dry_run_mode,
            "agents_count": len(self.agents)
        })
        
        try:
            # Create execution checkpoint
            checkpoint = self.rollback_manager.create_checkpoint(execution_id)
            
            results = {}
            triggered = False
            
            # Execute each agent in configured order
            for agent_name in self._get_execution_order():
                if agent_name not in self.agents:
                    continue
                    
                agent = self.agents[agent_name]
                agent_state = self.agent_states[agent_name]
                
                try:
                    self.logger.log_event("AGENT_EXECUTION_START", {
                        "execution_id": execution_id,
                        "agent_name": agent_name
                    })
                    
                    # Execute agent
                    result = agent.execute()
                    results[agent_name] = result
                    
                    # Update agent state
                    agent_state["last_execution"] = datetime.now()
                    agent_state["execution_count"] += 1
                    agent_state["status"] = "completed"
                    agent_state["last_error"] = None
                    
                    # Check if agent triggered
                    if result.get("triggered", False):
                        triggered = True
                        
                    self.logger.log_event("AGENT_EXECUTION_SUCCESS", {
                        "execution_id": execution_id,
                        "agent_name": agent_name,
                        "result": result
                    })
                    
                except Exception as e:
                    # Handle agent execution failure
                    error_msg = str(e)
                    agent_state["status"] = "failed"
                    agent_state["last_error"] = error_msg
                    
                    self.logger.log_event("AGENT_EXECUTION_FAILED", {
                        "execution_id": execution_id,
                        "agent_name": agent_name,
                        "error": error_msg
                    })
                    
                    # Decide whether to continue or rollback
                    if self._should_rollback_on_error(agent_name):
                        self.rollback_manager.rollback_to_checkpoint(checkpoint)
                        raise Exception(f"Critical agent {agent_name} failed: {error_msg}")
            
            # Record execution in history
            execution_record = {
                "execution_id": execution_id,
                "start_time": start_time,
                "end_time": datetime.now(),
                "dry_run": self.dry_run_mode,
                "results": results,
                "triggered": triggered
            }
            self.execution_history.append(execution_record)
            
            # Report to registry if triggered
            if triggered and not self.dry_run_mode:
                self.registry.report_execution(execution_record)
            
            self.logger.log_event("EXECUTION_CYCLE_COMPLETE", {
                "execution_id": execution_id,
                "triggered": triggered,
                "duration_seconds": (datetime.now() - start_time).total_seconds()
            })
            
            return triggered
            
        except Exception as e:
            self.logger.log_event("EXECUTION_CYCLE_FAILED", {
                "execution_id": execution_id,
                "error": str(e)
            })
            return False
    
    def _get_execution_order(self) -> List[str]:
        """Get the order in which agents should be executed."""
        order = self.config.get("orchestrator", {}).get("execution_order", [])
        if order:
            return [name for name in order if name in self.agents]
        else:
            return list(self.agents.keys())
    
    def _should_rollback_on_error(self, agent_name: str) -> bool:
        """Determine if an agent error should trigger rollback."""
        agent_config = self.config.get("agents", {}).get(agent_name, {})
        return agent_config.get("critical", False)
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status."""
        return {
            "orchestrator": {
                "dry_run_mode": self.dry_run_mode,
                "agents_count": len(self.agents),
                "execution_history_count": len(self.execution_history)
            },
            "agents": {
                name: {
                    **state,
                    "last_execution": state["last_execution"].isoformat() if state["last_execution"] else None
                }
                for name, state in self.agent_states.items()
            },
            "registry": self.registry.get_status(),
            "last_execution": self.execution_history[-1] if self.execution_history else None
        }
    
    def shutdown(self):
        """Graceful shutdown of the orchestrator."""
        self.logger.log_event("ORCHESTRATOR_SHUTDOWN", {
            "execution_count": len(self.execution_history),
            "agents_count": len(self.agents)
        })
        
        # Shutdown all agents
        for agent_name, agent in self.agents.items():
            try:
                agent.shutdown()
            except Exception as e:
                self.logger.log_event("AGENT_SHUTDOWN_ERROR", {
                    "agent_name": agent_name,
                    "error": str(e)
                })
        
        # Archive execution history
        self._archive_execution_history()
    
    def _archive_execution_history(self):
        """Archive execution history for compliance."""
        if not self.execution_history:
            return
            
        archive_path = Path("archives") / f"execution_history_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        archive_path.parent.mkdir(exist_ok=True)
        
        try:
            with open(archive_path, 'w') as f:
                json.dump(self.execution_history, f, indent=2, default=str)
            
            self.logger.log_event("HISTORY_ARCHIVED", {
                "archive_path": str(archive_path),
                "records_count": len(self.execution_history)
            })
        except Exception as e:
            self.logger.log_event("HISTORY_ARCHIVE_FAILED", {
                "error": str(e)
            })
