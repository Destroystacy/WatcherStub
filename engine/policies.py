"""
Enterprise Policy Engine for Orchestration System
Implements egress control, mutation budgets, and escalation policies
"""

import json
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Set, Optional, Any
import hashlib
import logging

logger = logging.getLogger(__name__)

class PolicyEngine:
    """Central policy enforcement for the orchestration system."""
    
    def __init__(self, config_path: str = "engine/policies.json"):
        self.config_path = Path(config_path)
        self.policies = self._load_policies()
        self.mutation_budget = MutationBudget(self.policies.get("mutation_limits", {}))
        self.egress_control = EgressControl(self.policies.get("egress_allow", []))
        self.escalation_matrix = EscalationMatrix(self.policies.get("escalations", {}))
        
    def _load_policies(self) -> Dict[str, Any]:
        """Load policy configuration from file."""
        try:
            if self.config_path.exists():
                with open(self.config_path, 'r') as f:
                    return json.load(f)
            else:
                return self._default_policies()
        except Exception as e:
            logger.error(f"Failed to load policies from {self.config_path}: {e}")
            return self._default_policies()
    
    def _default_policies(self) -> Dict[str, Any]:
        """Return default enterprise-grade policies."""
        return {
            "mutation_limits": {
                "per_day": 2,
                "max_delta": "small",
                "approval_required_for": ["CRITICAL", "HIGH"]
            },
            "egress_allow": [
                "api.replit.com",
                "registry.npmjs.org",
                "pypi.org",
                "github.com"
            ],
            "escalations": {
                "sla_breach": {
                    "threshold_minutes": 30,
                    "contacts": ["on_call_engineer", "team_lead"]
                },
                "canary_failure": {
                    "threshold_failures": 3,
                    "contacts": ["deployment_team", "security_team"]
                }
            },
            "secrets_scoping": {
                "rotation_days": 30,
                "per_module_capabilities": True
            }
        }
    
    def validate_mutation(self, mutation_block: Dict[str, Any]) -> Dict[str, Any]:
        """Validate a proposed mutation against policies."""
        return self.mutation_budget.validate_mutation(mutation_block)
    
    def check_egress(self, module_name: str, target_domain: str) -> bool:
        """Check if a module can access the target domain."""
        return self.egress_control.is_allowed(module_name, target_domain)
    
    def check_escalation(self, incident_type: str, context: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Check if an incident should trigger escalation."""
        return self.escalation_matrix.check_escalation(incident_type, context)


class MutationBudget:
    """Manages daily mutation budgets and approval workflows."""
    
    def __init__(self, config: Dict[str, Any]):
        self.per_day_limit = config.get("per_day", 2)
        self.max_delta = config.get("max_delta", "small")
        self.approval_required = config.get("approval_required_for", ["CRITICAL", "HIGH"])
        self.mutations_today = self._load_todays_mutations()
    
    def _load_todays_mutations(self) -> List[Dict[str, Any]]:
        """Load mutations executed today."""
        today = datetime.now().strftime("%Y-%m-%d")
        log_path = Path(f"logs/mutations_{today}.json")
        
        if log_path.exists():
            try:
                with open(log_path, 'r') as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"Failed to load today's mutations: {e}")
        
        return []
    
    def validate_mutation(self, mutation_block: Dict[str, Any]) -> Dict[str, Any]:
        """Validate mutation against budget and policies."""
        result = {
            "allowed": True,
            "reason": "",
            "requires_approval": False,
            "budget_remaining": self.per_day_limit - len(self.mutations_today)
        }
        
        # Check daily budget
        if len(self.mutations_today) >= self.per_day_limit:
            result["allowed"] = False
            result["reason"] = f"Daily mutation budget exceeded ({self.per_day_limit})"
            return result
        
        # Check risk level
        risk = mutation_block.get("risk", "MEDIUM")
        if risk in self.approval_required:
            result["requires_approval"] = True
            result["reason"] = f"Risk level {risk} requires approval"
        
        # Check delta size
        if not self._validate_delta_size(mutation_block.get("patch", [])):
            result["allowed"] = False
            result["reason"] = f"Mutation exceeds max_delta={self.max_delta}"
        
        return result
    
    def _validate_delta_size(self, patch: List[Dict[str, Any]]) -> bool:
        """Validate that patch size is within limits."""
        if self.max_delta == "small":
            return len(patch) <= 3
        elif self.max_delta == "medium":
            return len(patch) <= 10
        else:  # large
            return len(patch) <= 50
    
    def record_mutation(self, mutation_block: Dict[str, Any]):
        """Record an executed mutation."""
        today = datetime.now().strftime("%Y-%m-%d")
        log_path = Path(f"logs/mutations_{today}.json")
        
        self.mutations_today.append({
            **mutation_block,
            "executed_at": datetime.now().isoformat()
        })
        
        # Ensure logs directory exists
        log_path.parent.mkdir(exist_ok=True)
        
        with open(log_path, 'w') as f:
            json.dump(self.mutations_today, f, indent=2)


class EgressControl:
    """Controls outbound network access for modules."""
    
    def __init__(self, allowed_domains: List[str]):
        self.allowed_domains = set(allowed_domains)
        self.module_specific = {}  # Can be populated from module contracts
    
    def is_allowed(self, module_name: str, target_domain: str) -> bool:
        """Check if module can access target domain."""
        # Check global allowlist
        if target_domain in self.allowed_domains:
            return True
        
        # Check module-specific allowlist
        module_domains = self.module_specific.get(module_name, set())
        return target_domain in module_domains
    
    def add_module_domain(self, module_name: str, domain: str):
        """Add domain to module-specific allowlist."""
        if module_name not in self.module_specific:
            self.module_specific[module_name] = set()
        self.module_specific[module_name].add(domain)
    
    def audit_egress_attempt(self, module_name: str, target_domain: str, allowed: bool):
        """Log egress attempt for audit."""
        logger.info(f"EGRESS_AUDIT: {module_name} -> {target_domain} ({'ALLOWED' if allowed else 'DENIED'})")


class EscalationMatrix:
    """Handles incident escalation policies."""
    
    def __init__(self, escalation_config: Dict[str, Any]):
        self.escalations = escalation_config
        self.recent_escalations = {}
    
    def check_escalation(self, incident_type: str, context: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Check if incident should trigger escalation."""
        if incident_type not in self.escalations:
            return None
        
        escalation_rule = self.escalations[incident_type]
        
        # Check if escalation conditions are met
        if incident_type == "sla_breach":
            duration = context.get("duration_minutes", 0)
            if duration >= escalation_rule.get("threshold_minutes", 30):
                return self._create_escalation(incident_type, escalation_rule, context)
        
        elif incident_type == "canary_failure":
            failure_count = context.get("failure_count", 0)
            if failure_count >= escalation_rule.get("threshold_failures", 3):
                return self._create_escalation(incident_type, escalation_rule, context)
        
        return None
    
    def _create_escalation(self, incident_type: str, rule: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Create escalation event."""
        escalation = {
            "escalation_id": f"esc_{int(time.time())}",
            "incident_type": incident_type,
            "contacts": rule.get("contacts", []),
            "context": context,
            "created_at": datetime.now().isoformat(),
            "status": "OPEN"
        }
        
        # Record for deduplication
        self.recent_escalations[incident_type] = escalation
        
        return escalation


class CapabilityManager:
    """Manages module capabilities and secret scoping."""
    
    def __init__(self, policies: Dict[str, Any]):
        self.rotation_days = policies.get("secrets_scoping", {}).get("rotation_days", 30)
        self.per_module_capabilities = policies.get("secrets_scoping", {}).get("per_module_capabilities", True)
        self.capabilities = self._load_capabilities()
    
    def _load_capabilities(self) -> Dict[str, Dict[str, Any]]:
        """Load module capability definitions."""
        return {}
    
    def get_module_capabilities(self, module_name: str) -> Dict[str, Any]:
        """Get capabilities available to a specific module."""
        if self.per_module_capabilities:
            return self.capabilities.get(module_name, {})
        else:
            # Global capabilities (less secure)
            return self.capabilities.get("global", {})
    
    def check_capability_expiry(self) -> List[str]:
        """Check for capabilities that need rotation."""
        expired = []
        cutoff = datetime.now() - timedelta(days=self.rotation_days)
        
        for module_name, caps in self.capabilities.items():
            for cap_name, cap_data in caps.items():
                if isinstance(cap_data, dict) and "created_at" in cap_data:
                    created = datetime.fromisoformat(cap_data["created_at"])
                    if created < cutoff:
                        expired.append(f"{module_name}::{cap_name}")
        
        return expired


# Factory function for easy instantiation
def create_policy_engine(config_path: Optional[str] = None) -> PolicyEngine:
    """Create a policy engine with default or custom configuration."""
    if config_path:
        return PolicyEngine(config_path)
    else:
        return PolicyEngine()