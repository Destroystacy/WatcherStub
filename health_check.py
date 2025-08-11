#!/usr/bin/env python3
"""
Enterprise Health Check System
Validates configuration, monitors system state, and provides health endpoints
"""

import json
import time
import hashlib
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional
import logging
from tools.validate_contracts import ContractValidator

logger = logging.getLogger(__name__)

class HealthChecker:
    """Comprehensive health checking for the orchestration system."""
    
    def __init__(self):
        self.validator = ContractValidator()
        self.last_check_time = None
        self.cached_results = {}
        self.cache_ttl = 30  # seconds
    
    def get_system_health(self) -> Dict[str, Any]:
        """Get comprehensive system health status."""
        now = time.time()
        
        # Use cached results if available and fresh
        if (self.last_check_time and 
            now - self.last_check_time < self.cache_ttl and 
            self.cached_results):
            return self.cached_results
        
        health = {
            "timestamp": datetime.now().isoformat(),
            "overall_status": "healthy",
            "checks": {},
            "metrics": {},
            "warnings": [],
            "errors": []
        }
        
        # Configuration validation
        config_health = self._check_configuration_health()
        health["checks"]["configuration"] = config_health
        
        # System state checks
        state_health = self._check_system_state()
        health["checks"]["system_state"] = state_health
        
        # Resource checks
        resource_health = self._check_resources()
        health["checks"]["resources"] = resource_health
        
        # Policy compliance
        policy_health = self._check_policy_compliance()
        health["checks"]["policy_compliance"] = policy_health
        
        # Audit integrity
        audit_health = self._check_audit_integrity()
        health["checks"]["audit_integrity"] = audit_health
        
        # Determine overall status
        all_checks = [config_health, state_health, resource_health, policy_health, audit_health]
        if any(check["status"] == "critical" for check in all_checks):
            health["overall_status"] = "critical"
        elif any(check["status"] == "warning" for check in all_checks):
            health["overall_status"] = "warning"
        
        # Collect warnings and errors
        for check in all_checks:
            health["warnings"].extend(check.get("warnings", []))
            health["errors"].extend(check.get("errors", []))
        
        # System metrics
        health["metrics"] = self._collect_metrics()
        
        # Cache results
        self.cached_results = health
        self.last_check_time = now
        
        return health
    
    def _check_configuration_health(self) -> Dict[str, Any]:
        """Validate all configuration files."""
        result = {
            "status": "healthy",
            "details": {},
            "warnings": [],
            "errors": []
        }
        
        # Check chain configuration
        chain_config_path = Path("chain_config.json")
        if chain_config_path.exists():
            try:
                with open(chain_config_path) as f:
                    chain_config = json.load(f)
                
                validation = self.validator.validate_chain_config(chain_config)
                result["details"]["chain_config"] = {
                    "valid": validation["valid"],
                    "path": str(chain_config_path)
                }
                
                if not validation["valid"]:
                    result["status"] = "critical"
                    result["errors"].extend(validation["errors"])
                elif validation["warnings"]:
                    result["status"] = "warning"
                    result["warnings"].extend(validation["warnings"])
                    
            except Exception as e:
                result["status"] = "critical"
                result["errors"].append(f"Failed to load chain config: {e}")
        else:
            result["status"] = "critical"
            result["errors"].append("Chain configuration file not found")
        
        # Check registry
        registry_path = Path("registry.json")
        if registry_path.exists():
            try:
                with open(registry_path) as f:
                    registry = json.load(f)
                
                result["details"]["registry"] = {
                    "modules_count": len(registry.get("modules", {})),
                    "path": str(registry_path)
                }
                
            except Exception as e:
                result["status"] = "warning"
                result["warnings"].append(f"Failed to load registry: {e}")
        
        # Check policy configuration
        policy_path = Path("engine/policies.json")
        if policy_path.exists():
            try:
                with open(policy_path) as f:
                    policies = json.load(f)
                
                result["details"]["policies"] = {
                    "mutation_limits": policies.get("mutation_limits", {}),
                    "egress_domains": len(policies.get("egress_allow", [])),
                    "path": str(policy_path)
                }
                
            except Exception as e:
                result["status"] = "warning"
                result["warnings"].append(f"Failed to load policies: {e}")
        
        return result
    
    def _check_system_state(self) -> Dict[str, Any]:
        """Check system operational state."""
        result = {
            "status": "healthy",
            "details": {},
            "warnings": [],
            "errors": []
        }
        
        # Check status file
        status_path = Path("status.json")
        if status_path.exists():
            try:
                with open(status_path) as f:
                    status = json.load(f)
                
                result["details"]["status"] = {
                    "last_update": status.get("last_update"),
                    "active_modules": len(status.get("modules", {})),
                    "execution_count": status.get("execution_count", 0)
                }
                
                # Check if status is recent
                last_update = status.get("last_update")
                if last_update:
                    try:
                        update_time = datetime.fromisoformat(last_update.replace('Z', '+00:00'))
                        age_minutes = (datetime.now() - update_time.replace(tzinfo=None)).total_seconds() / 60
                        
                        if age_minutes > 10:
                            result["status"] = "warning"
                            result["warnings"].append(f"Status file is {age_minutes:.1f} minutes old")
                    except:
                        result["warnings"].append("Could not parse status timestamp")
                
            except Exception as e:
                result["status"] = "warning"
                result["warnings"].append(f"Failed to load status: {e}")
        
        # Check for active execution cycles
        logs_dir = Path("logs")
        if logs_dir.exists():
            recent_logs = list(logs_dir.glob("*.jsonl"))
            result["details"]["logs"] = {
                "log_files": len(recent_logs),
                "audit_log_exists": (logs_dir / "audit.jsonl").exists()
            }
        
        return result
    
    def _check_resources(self) -> Dict[str, Any]:
        """Check system resources and limits."""
        result = {
            "status": "healthy",
            "details": {},
            "warnings": [],
            "errors": []
        }
        
        # Check disk usage
        try:
            import shutil
            total, used, free = shutil.disk_usage(".")
            
            usage_percent = (used / total) * 100
            result["details"]["disk"] = {
                "total_gb": round(total / (1024**3), 2),
                "used_gb": round(used / (1024**3), 2),
                "free_gb": round(free / (1024**3), 2),
                "usage_percent": round(usage_percent, 1)
            }
            
            if usage_percent > 90:
                result["status"] = "critical"
                result["errors"].append(f"Disk usage critical: {usage_percent:.1f}%")
            elif usage_percent > 75:
                result["status"] = "warning"
                result["warnings"].append(f"Disk usage high: {usage_percent:.1f}%")
                
        except Exception as e:
            result["warnings"].append(f"Could not check disk usage: {e}")
        
        # Check file counts
        work_dirs = ["rollback", "archives", "logs", "chain_logs"]
        for dir_name in work_dirs:
            dir_path = Path(dir_name)
            if dir_path.exists() and dir_path.is_dir():
                file_count = len(list(dir_path.rglob("*")))
                result["details"][f"{dir_name}_files"] = file_count
                
                if file_count > 10000:
                    result["status"] = "warning"
                    result["warnings"].append(f"High file count in {dir_name}: {file_count}")
        
        return result
    
    def _check_policy_compliance(self) -> Dict[str, Any]:
        """Check policy compliance status."""
        result = {
            "status": "healthy",
            "details": {},
            "warnings": [],
            "errors": []
        }
        
        # Check mutation budget
        today = datetime.now().strftime("%Y-%m-%d")
        mutations_file = Path(f"logs/mutations_{today}.json")
        
        if mutations_file.exists():
            try:
                with open(mutations_file) as f:
                    mutations = json.load(f)
                
                mutation_count = len(mutations)
                result["details"]["mutations_today"] = mutation_count
                
                # Check against policy limit (default 2)
                policy_limit = 2
                policy_path = Path("engine/policies.json")
                if policy_path.exists():
                    try:
                        with open(policy_path) as f:
                            policies = json.load(f)
                        policy_limit = policies.get("mutation_limits", {}).get("per_day", 2)
                    except:
                        pass
                
                if mutation_count >= policy_limit:
                    result["status"] = "warning"
                    result["warnings"].append(f"Mutation budget reached: {mutation_count}/{policy_limit}")
                
            except Exception as e:
                result["warnings"].append(f"Could not check mutation budget: {e}")
        else:
            result["details"]["mutations_today"] = 0
        
        return result
    
    def _check_audit_integrity(self) -> Dict[str, Any]:
        """Check audit log integrity."""
        result = {
            "status": "healthy",
            "details": {},
            "warnings": [],
            "errors": []
        }
        
        audit_path = Path("logs/audit.jsonl")
        if audit_path.exists():
            try:
                line_count = 0
                corrupted_lines = 0
                
                with open(audit_path) as f:
                    for line_num, line in enumerate(f, 1):
                        line_count += 1
                        try:
                            event = json.loads(line.strip())
                            
                            # Verify hash if present
                            if "hash" in event:
                                event_copy = event.copy()
                                stored_hash = event_copy.pop("hash")
                                computed_hash = hashlib.sha256(
                                    json.dumps(event_copy, sort_keys=True).encode()
                                ).hexdigest()
                                
                                if stored_hash != computed_hash:
                                    corrupted_lines += 1
                                    
                        except json.JSONDecodeError:
                            corrupted_lines += 1
                
                result["details"]["audit_log"] = {
                    "total_lines": line_count,
                    "corrupted_lines": corrupted_lines,
                    "integrity_percent": round((1 - corrupted_lines/line_count) * 100, 2) if line_count > 0 else 100
                }
                
                if corrupted_lines > 0:
                    result["status"] = "critical"
                    result["errors"].append(f"Audit log has {corrupted_lines} corrupted entries")
                
            except Exception as e:
                result["status"] = "warning"
                result["warnings"].append(f"Could not verify audit log: {e}")
        else:
            result["details"]["audit_log"] = {"exists": False}
            result["warnings"].append("Audit log file not found")
        
        return result
    
    def _collect_metrics(self) -> Dict[str, Any]:
        """Collect system metrics."""
        metrics = {
            "uptime_seconds": 0,
            "total_files": 0,
            "config_last_modified": None
        }
        
        # Count total files
        try:
            metrics["total_files"] = len(list(Path(".").rglob("*")))
        except:
            pass
        
        # Check config modification time
        chain_config_path = Path("chain_config.json")
        if chain_config_path.exists():
            try:
                mod_time = chain_config_path.stat().st_mtime
                metrics["config_last_modified"] = datetime.fromtimestamp(mod_time).isoformat()
            except:
                pass
        
        return metrics
    
    def get_health_summary(self) -> str:
        """Get a human-readable health summary."""
        health = self.get_system_health()
        
        status_emoji = {
            "healthy": "✅",
            "warning": "⚠️",
            "critical": "❌"
        }
        
        summary = f"{status_emoji.get(health['overall_status'], '❓')} System Status: {health['overall_status'].upper()}\n"
        
        if health['errors']:
            summary += f"\n❌ Critical Issues ({len(health['errors'])}):\n"
            for error in health['errors'][:3]:  # Show first 3
                summary += f"  • {error}\n"
            if len(health['errors']) > 3:
                summary += f"  • ... and {len(health['errors']) - 3} more\n"
        
        if health['warnings']:
            summary += f"\n⚠️  Warnings ({len(health['warnings'])}):\n"
            for warning in health['warnings'][:3]:  # Show first 3
                summary += f"  • {warning}\n"
            if len(health['warnings']) > 3:
                summary += f"  • ... and {len(health['warnings']) - 3} more\n"
        
        # Show key metrics
        metrics = health['metrics']
        summary += f"\n📊 Key Metrics:\n"
        summary += f"  • Total Files: {metrics.get('total_files', 'unknown')}\n"
        
        # Show configuration status
        config_check = health['checks'].get('configuration', {})
        if 'chain_config' in config_check.get('details', {}):
            chain_status = config_check['details']['chain_config']
            summary += f"  • Chain Config: {'✅' if chain_status['valid'] else '❌'}\n"
        
        return summary

def main():
    """Command-line interface for health checking."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Enterprise Health Checker")
    parser.add_argument("--json", action="store_true", help="Output JSON format")
    parser.add_argument("--summary", action="store_true", help="Output human-readable summary")
    parser.add_argument("--check", choices=["config", "system", "resources", "policy", "audit"], help="Run specific check")
    
    args = parser.parse_args()
    
    checker = HealthChecker()
    
    if args.check:
        # Run specific check
        if args.check == "config":
            result = checker._check_configuration_health()
        elif args.check == "system":
            result = checker._check_system_state()
        elif args.check == "resources":
            result = checker._check_resources()
        elif args.check == "policy":
            result = checker._check_policy_compliance()
        elif args.check == "audit":
            result = checker._check_audit_integrity()
        
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            print(f"{args.check.title()} Health: {result['status']}")
            for error in result.get('errors', []):
                print(f"❌ {error}")
            for warning in result.get('warnings', []):
                print(f"⚠️  {warning}")
    else:
        # Run full health check
        health = checker.get_system_health()
        
        if args.json:
            print(json.dumps(health, indent=2))
        elif args.summary:
            print(checker.get_health_summary())
        else:
            # Default output
            status = health['overall_status']
            print(f"Overall Status: {status.upper()}")
            
            if health['errors']:
                print(f"\nErrors: {len(health['errors'])}")
                for error in health['errors']:
                    print(f"  - {error}")
            
            if health['warnings']:
                print(f"\nWarnings: {len(health['warnings'])}")
                for warning in health['warnings']:
                    print(f"  - {warning}")
            
            print(f"\nChecks completed at: {health['timestamp']}")
    
    # Exit with appropriate code
    health = checker.get_system_health()
    if health['overall_status'] == 'critical':
        return 2
    elif health['overall_status'] == 'warning':
        return 1
    else:
        return 0

if __name__ == "__main__":
    exit(main())