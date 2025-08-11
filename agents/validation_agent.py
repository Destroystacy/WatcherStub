"""
Validation agent that performs comprehensive system validation checks.
Handles syntax validation, security checks, and compliance verification.
"""

import json
import re
import hashlib
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
from pathlib import Path

from .base_agent import BaseAgent, ValidationMixin, RetryMixin

class ValidationAgent(BaseAgent, ValidationMixin, RetryMixin):
    """
    Agent responsible for comprehensive system validation and compliance checks.
    """
    
    def __init__(self, name: str, config: Dict[str, Any], logger):
        """Initialize validation agent with configuration."""
        super().__init__(name, config, logger)
        
        # Validation-specific state
        self.validation_types = self.agent_config.get("validation_types", 
                                                     ["syntax", "security", "compliance"])
        self.validation_rules = self.agent_config.get("validation_rules", {})
        self.validation_history = []
        self.failed_validations = []
        
        # Configuration
        self.strict_mode = self.agent_config.get("strict_mode", True)
        self.max_errors = self.agent_config.get("max_errors", 10)
        self.validation_timeout = self.agent_config.get("timeout", 120)
        
        # Work directories
        self.validation_dir = self.work_dir / "validations"
        self.reports_dir = self.work_dir / "reports"
        self.rules_dir = self.work_dir / "rules"
        
        for directory in [self.validation_dir, self.reports_dir, self.rules_dir]:
            directory.mkdir(exist_ok=True)
        
        # Load validation rules and history
        self._load_validation_rules()
        self._load_validation_history()
    
    def _load_validation_rules(self):
        """Load validation rules from configuration and files."""
        # Load built-in rules
        self._setup_builtin_rules()
        
        # Load custom rules from files
        for rules_file in self.rules_dir.glob("*.json"):
            try:
                with open(rules_file, 'r') as f:
                    custom_rules = json.load(f)
                    for rule_type, rules in custom_rules.items():
                        if rule_type not in self.validation_rules:
                            self.validation_rules[rule_type] = []
                        self.validation_rules[rule_type].extend(rules)
                
                self.logger.log_event("VALIDATION_RULES_LOADED", {
                    "agent_name": self.name,
                    "rules_file": str(rules_file),
                    "rule_types": list(custom_rules.keys())
                })
                
            except Exception as e:
                self.logger.log_event("VALIDATION_RULES_LOAD_FAILED", {
                    "agent_name": self.name,
                    "rules_file": str(rules_file),
                    "error": str(e)
                })
    
    def _setup_builtin_rules(self):
        """Set up built-in validation rules."""
        self.validation_rules = {
            "syntax": [
                {
                    "name": "json_syntax",
                    "description": "Validate JSON file syntax",
                    "pattern": r"\.json$",
                    "validator": "json_validator"
                },
                {
                    "name": "python_syntax",
                    "description": "Validate Python file syntax",
                    "pattern": r"\.py$",
                    "validator": "python_validator"
                }
            ],
            "security": [
                {
                    "name": "no_hardcoded_passwords",
                    "description": "Check for hardcoded passwords",
                    "pattern": r"(password|pwd|pass)\s*=\s*['\"][^'\"]+['\"]",
                    "validator": "regex_validator",
                    "severity": "high"
                },
                {
                    "name": "no_api_keys_in_code",
                    "description": "Check for hardcoded API keys",
                    "pattern": r"(api_key|apikey|secret)\s*=\s*['\"][a-zA-Z0-9]{20,}['\"]",
                    "validator": "regex_validator",
                    "severity": "high"
                }
            ],
            "compliance": [
                {
                    "name": "log_retention",
                    "description": "Verify log files exist and are recent",
                    "validator": "log_retention_validator"
                },
                {
                    "name": "config_completeness",
                    "description": "Verify configuration completeness",
                    "validator": "config_completeness_validator"
                }
            ]
        }
    
    def _load_validation_history(self):
        """Load validation history from disk."""
        history_file = self.work_dir / "validation_history.json"
        if history_file.exists():
            try:
                with open(history_file, 'r') as f:
                    history_data = json.load(f)
                    self.validation_history = history_data.get("history", [])
                    self.failed_validations = history_data.get("failed", [])
                    
                self.logger.log_event("VALIDATION_HISTORY_LOADED", {
                    "agent_name": self.name,
                    "history_count": len(self.validation_history),
                    "failed_count": len(self.failed_validations)
                })
                
            except Exception as e:
                self.logger.log_event("VALIDATION_HISTORY_LOAD_FAILED", {
                    "agent_name": self.name,
                    "error": str(e)
                })
    
    def _save_validation_history(self):
        """Save validation history to disk."""
        history_file = self.work_dir / "validation_history.json"
        history_data = {
            "history": self.validation_history[-100:],  # Keep last 100 entries
            "failed": self.failed_validations[-50:],    # Keep last 50 failures
            "last_updated": datetime.now().isoformat()
        }
        
        try:
            with open(history_file, 'w') as f:
                json.dump(history_data, f, indent=2, default=str)
        except Exception as e:
            self.logger.log_event("VALIDATION_HISTORY_SAVE_FAILED", {
                "agent_name": self.name,
                "error": str(e)
            })
    
    def execute(self) -> Dict[str, Any]:
        """Execute validation cycle."""
        if not self.pre_execute_check():
            return {
                "triggered": False,
                "status": "skipped",
                "data": {},
                "errors": ["Pre-execution check failed"]
            }
        
        validation_id = f"validation_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        result = {
            "triggered": False,
            "status": "completed",
            "data": {
                "validation_id": validation_id,
                "validation_time": datetime.now().isoformat(),
                "validation_results": {},
                "total_errors": 0,
                "total_warnings": 0
            },
            "errors": []
        }
        
        try:
            validation_results = {}
            total_errors = 0
            total_warnings = 0
            
            # Run each validation type
            for validation_type in self.validation_types:
                try:
                    self.logger.log_event("VALIDATION_TYPE_START", {
                        "agent_name": self.name,
                        "validation_id": validation_id,
                        "validation_type": validation_type
                    })
                    
                    type_result = self._run_validation_type(validation_type)
                    validation_results[validation_type] = type_result
                    
                    total_errors += type_result.get("errors", 0)
                    total_warnings += type_result.get("warnings", 0)
                    
                    self.logger.log_event("VALIDATION_TYPE_COMPLETE", {
                        "agent_name": self.name,
                        "validation_id": validation_id,
                        "validation_type": validation_type,
                        "errors": type_result.get("errors", 0),
                        "warnings": type_result.get("warnings", 0)
                    })
                    
                except Exception as e:
                    error_msg = str(e)
                    result["errors"].append(f"Validation type {validation_type}: {error_msg}")
                    
                    self.logger.log_event("VALIDATION_TYPE_FAILED", {
                        "agent_name": self.name,
                        "validation_id": validation_id,
                        "validation_type": validation_type,
                        "error": error_msg
                    })
            
            result["data"]["validation_results"] = validation_results
            result["data"]["total_errors"] = total_errors
            result["data"]["total_warnings"] = total_warnings
            
            # Determine if validation triggered (errors/warnings found)
            if total_errors > 0 or total_warnings > 0:
                result["triggered"] = True
            
            # Check if errors exceed threshold
            if total_errors > self.max_errors:
                result["status"] = "failed"
                result["errors"].append(f"Error count {total_errors} exceeds maximum {self.max_errors}")
            elif total_errors > 0:
                result["status"] = "completed_with_errors"
            
            # Record validation in history
            validation_record = {
                "validation_id": validation_id,
                "timestamp": datetime.now().isoformat(),
                "validation_types": self.validation_types,
                "results": validation_results,
                "total_errors": total_errors,
                "total_warnings": total_warnings,
                "status": result["status"]
            }
            
            self.validation_history.append(validation_record)
            
            # Track failed validations separately
            if total_errors > 0:
                self.failed_validations.append(validation_record)
            
            # Generate validation report
            report_path = self._generate_validation_report(validation_record)
            result["data"]["report_path"] = str(report_path) if report_path else None
            
            # Save updated history
            self._save_validation_history()
            
        except Exception as e:
            error_msg = str(e)
            result["errors"].append(error_msg)
            result["status"] = "failed"
            
            self.logger.log_event("VALIDATION_EXECUTION_FAILED", {
                "agent_name": self.name,
                "validation_id": validation_id,
                "error": error_msg
            })
        
        self.post_execute_cleanup(result)
        return result
    
    def _run_validation_type(self, validation_type: str) -> Dict[str, Any]:
        """Run validation for a specific type."""
        rules = self.validation_rules.get(validation_type, [])
        
        type_result = {
            "validation_type": validation_type,
            "rules_checked": len(rules),
            "errors": 0,
            "warnings": 0,
            "issues": []
        }
        
        for rule in rules:
            try:
                rule_result = self._apply_validation_rule(rule)
                
                if rule_result["issues"]:
                    type_result["issues"].extend(rule_result["issues"])
                    
                    for issue in rule_result["issues"]:
                        if issue["severity"] == "error":
                            type_result["errors"] += 1
                        elif issue["severity"] == "warning":
                            type_result["warnings"] += 1
                
            except Exception as e:
                error_issue = {
                    "rule": rule.get("name", "unknown"),
                    "severity": "error",
                    "message": f"Rule execution failed: {str(e)}",
                    "file": "system",
                    "line": 0
                }
                type_result["issues"].append(error_issue)
                type_result["errors"] += 1
        
        return type_result
    
    def _apply_validation_rule(self, rule: Dict[str, Any]) -> Dict[str, Any]:
        """Apply a single validation rule."""
        validator_name = rule.get("validator")
        rule_result = {
            "rule": rule.get("name", "unknown"),
            "issues": []
        }
        
        if validator_name == "json_validator":
            issues = self._validate_json_files(rule)
        elif validator_name == "python_validator":
            issues = self._validate_python_files(rule)
        elif validator_name == "regex_validator":
            issues = self._validate_regex_pattern(rule)
        elif validator_name == "log_retention_validator":
            issues = self._validate_log_retention(rule)
        elif validator_name == "config_completeness_validator":
            issues = self._validate_config_completeness(rule)
        else:
            issues = [{
                "rule": rule.get("name", "unknown"),
                "severity": "error",
                "message": f"Unknown validator: {validator_name}",
                "file": "system",
                "line": 0
            }]
        
        rule_result["issues"] = issues
        return rule_result
    
    def _validate_json_files(self, rule: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Validate JSON file syntax."""
        issues = []
        pattern = rule.get("pattern", r"\.json$")
        
        # Find JSON files to validate
        for json_file in Path(".").rglob("*.json"):
            if re.search(pattern, str(json_file)):
                try:
                    with open(json_file, 'r') as f:
                        json.load(f)
                except json.JSONDecodeError as e:
                    issues.append({
                        "rule": rule.get("name", "json_syntax"),
                        "severity": "error",
                        "message": f"JSON syntax error: {str(e)}",
                        "file": str(json_file),
                        "line": getattr(e, 'lineno', 0)
                    })
                except Exception as e:
                    issues.append({
                        "rule": rule.get("name", "json_syntax"),
                        "severity": "error",
                        "message": f"File read error: {str(e)}",
                        "file": str(json_file),
                        "line": 0
                    })
        
        return issues
    
    def _validate_python_files(self, rule: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Validate Python file syntax."""
        issues = []
        pattern = rule.get("pattern", r"\.py$")
        
        # Find Python files to validate
        for py_file in Path(".").rglob("*.py"):
            if re.search(pattern, str(py_file)):
                try:
                    with open(py_file, 'r') as f:
                        content = f.read()
                    
                    compile(content, str(py_file), 'exec')
                    
                except SyntaxError as e:
                    issues.append({
                        "rule": rule.get("name", "python_syntax"),
                        "severity": "error",
                        "message": f"Python syntax error: {str(e)}",
                        "file": str(py_file),
                        "line": getattr(e, 'lineno', 0)
                    })
                except Exception as e:
                    issues.append({
                        "rule": rule.get("name", "python_syntax"),
                        "severity": "warning",
                        "message": f"File validation error: {str(e)}",
                        "file": str(py_file),
                        "line": 0
                    })
        
        return issues
    
    def _validate_regex_pattern(self, rule: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Validate files against regex patterns."""
        issues = []
        pattern = rule.get("pattern", "")
        file_pattern = rule.get("file_pattern", r"\.(py|json|txt|md)$")
        severity = rule.get("severity", "warning")
        
        if not pattern:
            return issues
        
        # Search in relevant files
        for file_path in Path(".").rglob("*"):
            if file_path.is_file() and re.search(file_pattern, str(file_path)):
                try:
                    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read()
                    
                    matches = re.finditer(pattern, content, re.MULTILINE | re.IGNORECASE)
                    for match in matches:
                        line_num = content[:match.start()].count('\n') + 1
                        issues.append({
                            "rule": rule.get("name", "regex_check"),
                            "severity": severity,
                            "message": f"{rule.get('description', 'Pattern match')}: {match.group()}",
                            "file": str(file_path),
                            "line": line_num
                        })
                        
                except Exception:
                    continue  # Skip files that can't be read
        
        return issues
    
    def _validate_log_retention(self, rule: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Validate log file retention and availability."""
        issues = []
        logs_dir = Path("logs")
        
        if not logs_dir.exists():
            issues.append({
                "rule": rule.get("name", "log_retention"),
                "severity": "error",
                "message": "Logs directory does not exist",
                "file": "logs",
                "line": 0
            })
            return issues
        
        # Check for recent log files
        recent_logs = []
        cutoff_time = datetime.now().timestamp() - (24 * 60 * 60)  # 24 hours ago
        
        for log_file in logs_dir.glob("*.log"):
            if log_file.stat().st_mtime > cutoff_time:
                recent_logs.append(log_file)
        
        if not recent_logs:
            issues.append({
                "rule": rule.get("name", "log_retention"),
                "severity": "warning",
                "message": "No recent log files found (within 24 hours)",
                "file": str(logs_dir),
                "line": 0
            })
        
        # Check for compliance audit logs
        compliance_logs = list(logs_dir.glob("compliance_audit_*.jsonl"))
        if not compliance_logs:
            issues.append({
                "rule": rule.get("name", "log_retention"),
                "severity": "error",
                "message": "No compliance audit logs found",
                "file": str(logs_dir),
                "line": 0
            })
        
        return issues
    
    def _validate_config_completeness(self, rule: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Validate configuration completeness."""
        issues = []
        config_file = Path("config.json")
        
        if not config_file.exists():
            issues.append({
                "rule": rule.get("name", "config_completeness"),
                "severity": "warning",
                "message": "Configuration file not found (using defaults)",
                "file": "config.json",
                "line": 0
            })
            return issues
        
        try:
            with open(config_file, 'r') as f:
                config = json.load(f)
            
            # Check for required configuration sections
            required_sections = ["agents", "logging", "orchestrator"]
            for section in required_sections:
                if section not in config:
                    issues.append({
                        "rule": rule.get("name", "config_completeness"),
                        "severity": "warning",
                        "message": f"Missing configuration section: {section}",
                        "file": "config.json",
                        "line": 0
                    })
            
            # Check agent configurations
            agents = config.get("agents", {})
            for agent_name, agent_config in agents.items():
                if not isinstance(agent_config, dict):
                    issues.append({
                        "rule": rule.get("name", "config_completeness"),
                        "severity": "error",
                        "message": f"Invalid agent configuration: {agent_name}",
                        "file": "config.json",
                        "line": 0
                    })
                elif "enabled" not in agent_config:
                    issues.append({
                        "rule": rule.get("name", "config_completeness"),
                        "severity": "warning",
                        "message": f"Agent {agent_name} missing 'enabled' field",
                        "file": "config.json",
                        "line": 0
                    })
            
        except Exception as e:
            issues.append({
                "rule": rule.get("name", "config_completeness"),
                "severity": "error",
                "message": f"Config file validation error: {str(e)}",
                "file": "config.json",
                "line": 0
            })
        
        return issues
    
    def _generate_validation_report(self, validation_record: Dict[str, Any]) -> Optional[Path]:
        """Generate a detailed validation report."""
        try:
            report_file = self.reports_dir / f"validation_report_{validation_record['validation_id']}.json"
            
            report = {
                "report_type": "validation",
                "generated_at": datetime.now().isoformat(),
                "agent_name": self.name,
                "validation_record": validation_record,
                "summary": {
                    "total_errors": validation_record["total_errors"],
                    "total_warnings": validation_record["total_warnings"],
                    "validation_types": validation_record["validation_types"],
                    "status": validation_record["status"]
                },
                "recommendations": self._generate_recommendations(validation_record)
            }
            
            with open(report_file, 'w') as f:
                json.dump(report, f, indent=2, default=str)
            
            self.logger.log_event("VALIDATION_REPORT_GENERATED", {
                "agent_name": self.name,
                "validation_id": validation_record["validation_id"],
                "report_path": str(report_file)
            })
            
            return report_file
            
        except Exception as e:
            self.logger.log_event("VALIDATION_REPORT_FAILED", {
                "agent_name": self.name,
                "validation_id": validation_record["validation_id"],
                "error": str(e)
            })
            return None
    
    def _generate_recommendations(self, validation_record: Dict[str, Any]) -> List[str]:
        """Generate recommendations based on validation results."""
        recommendations = []
        
        for validation_type, type_result in validation_record["results"].items():
            errors = type_result.get("errors", 0)
            warnings = type_result.get("warnings", 0)
            
            if errors > 0:
                recommendations.append(
                    f"Address {errors} error(s) in {validation_type} validation"
                )
            
            if warnings > 5:
                recommendations.append(
                    f"Consider addressing {warnings} warning(s) in {validation_type} validation"
                )
        
        # General recommendations
        if validation_record["total_errors"] > self.max_errors / 2:
            recommendations.append("Consider reviewing validation rules and system configuration")
        
        if not recommendations:
            recommendations.append("All validations passed successfully")
        
        return recommendations
    
    def validate_config(self) -> bool:
        """Validate validation agent configuration."""
        # Validate validation types
        if not self.validation_types:
            self.logger.log_event("VALIDATION_NO_TYPES", {
                "agent_name": self.name
            })
            return False
        
        # Validate known validation types
        known_types = ["syntax", "security", "compliance"]
        for validation_type in self.validation_types:
            if validation_type not in known_types:
                self.logger.log_event("VALIDATION_UNKNOWN_TYPE", {
                    "agent_name": self.name,
                    "validation_type": validation_type,
                    "known_types": known_types
                })
        
        # Validate max errors threshold
        if self.max_errors < 1:
            self.logger.log_event("VALIDATION_INVALID_MAX_ERRORS", {
                "agent_name": self.name,
                "max_errors": self.max_errors
            })
            return False
        
        return True
    
    def get_validation_status(self) -> Dict[str, Any]:
        """Get detailed validation status information."""
        recent_validations = self.validation_history[-10:] if self.validation_history else []
        recent_failures = self.failed_validations[-5:] if self.failed_validations else []
        
        return {
            "validation_types": self.validation_types,
            "total_validations": len(self.validation_history),
            "failed_validations": len(self.failed_validations),
            "success_rate": (
                (len(self.validation_history) - len(self.failed_validations)) / 
                len(self.validation_history) * 100
                if self.validation_history else 0
            ),
            "strict_mode": self.strict_mode,
            "max_errors": self.max_errors,
            "recent_validations": recent_validations,
            "recent_failures": recent_failures,
            "validation_rules_count": {
                rule_type: len(rules) 
                for rule_type, rules in self.validation_rules.items()
            }
        }
