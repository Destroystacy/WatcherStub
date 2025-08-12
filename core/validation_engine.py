#!/usr/bin/env python3
"""
Enhanced Validation Engine with Pre-validation, Retry Logic, and Intelligent Error Handling
Addresses the 50% validation failure rate issue through comprehensive validation improvements.
"""

import json
import time
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
import threading
import hashlib

@dataclass
class ValidationResult:
    """Structured validation result with detailed feedback."""
    passed: bool
    score: float  # 0-100
    errors: List[str]
    warnings: List[str]
    suggestions: List[str]
    execution_time_ms: float
    validation_type: str
    confidence: float  # 0-1

class ValidationCache:
    """Intelligent caching system for validation results."""
    
    def __init__(self, max_size: int = 1000, ttl_minutes: int = 60):
        self.cache = {}
        self.max_size = max_size
        self.ttl_minutes = ttl_minutes
        self.lock = threading.Lock()
    
    def _generate_key(self, data: Any) -> str:
        """Generate cache key from validation data."""
        data_str = json.dumps(data, sort_keys=True, default=str)
        return hashlib.sha256(data_str.encode()).hexdigest()
    
    def get(self, data: Any) -> Optional[ValidationResult]:
        """Get cached validation result if available and not expired."""
        key = self._generate_key(data)
        with self.lock:
            if key in self.cache:
                result, timestamp = self.cache[key]
                if datetime.now() - timestamp < timedelta(minutes=self.ttl_minutes):
                    return result
                else:
                    del self.cache[key]
        return None
    
    def set(self, data: Any, result: ValidationResult):
        """Cache validation result with timestamp."""
        key = self._generate_key(data)
        with self.lock:
            # Evict oldest entries if cache is full
            if len(self.cache) >= self.max_size:
                oldest_key = min(self.cache.keys(), key=lambda k: self.cache[k][1])
                del self.cache[oldest_key]
            
            self.cache[key] = (result, datetime.now())

class EnhancedValidationEngine:
    """Enhanced validation engine with intelligent pre-validation and retry logic."""
    
    def __init__(self):
        self.cache = ValidationCache()
        self.validation_history = []
        self.retry_strategies = self._load_retry_strategies()
        self.validation_rules = self._load_validation_rules()
        self.performance_metrics = {
            "total_validations": 0,
            "successful_validations": 0,
            "cached_validations": 0,
            "retry_successes": 0
        }
    
    def _load_retry_strategies(self) -> Dict[str, Any]:
        """Load retry strategies for different validation failure types."""
        return {
            "network_timeout": {
                "max_retries": 3,
                "base_delay": 1.0,
                "exponential_backoff": True,
                "jitter": True
            },
            "resource_unavailable": {
                "max_retries": 5,
                "base_delay": 2.0,
                "exponential_backoff": True,
                "jitter": True
            },
            "validation_error": {
                "max_retries": 2,
                "base_delay": 0.5,
                "exponential_backoff": False,
                "jitter": False
            },
            "dependency_failure": {
                "max_retries": 4,
                "base_delay": 1.5,
                "exponential_backoff": True,
                "jitter": True
            }
        }
    
    def _load_validation_rules(self) -> Dict[str, Any]:
        """Load enhanced validation rules with intelligent scoring."""
        return {
            "bundle_validation": {
                "required_fields": ["id", "version", "type", "manifest"],
                "optional_fields": ["description", "tags", "dependencies"],
                "version_pattern": r"^\d+\.\d+\.\d+$",
                "max_size_mb": 100,
                "allowed_types": ["agent", "workflow", "template", "config"],
                "security_checks": True
            },
            "workflow_validation": {
                "required_fields": ["name", "steps", "trigger"],
                "step_validation": True,
                "dependency_check": True,
                "resource_validation": True,
                "timeout_limits": {"min": 1, "max": 3600}
            },
            "configuration_validation": {
                "schema_validation": True,
                "environment_check": True,
                "dependency_resolution": True,
                "security_validation": True
            },
            "governance_validation": {
                "policy_compliance": True,
                "approval_workflow": True,
                "audit_requirements": True,
                "signature_validation": True
            }
        }
    
    def pre_validate(self, data: Dict[str, Any], validation_type: str) -> ValidationResult:
        """Perform lightweight pre-validation to catch obvious issues early."""
        start_time = time.time()
        errors = []
        warnings = []
        suggestions = []
        
        # Check for null/empty data
        if not data:
            errors.append("Validation data is empty or null")
            return ValidationResult(
                passed=False,
                score=0.0,
                errors=errors,
                warnings=warnings,
                suggestions=["Provide valid input data"],
                execution_time_ms=(time.time() - start_time) * 1000,
                validation_type=validation_type,
                confidence=1.0
            )
        
        # Type-specific pre-validation
        if validation_type == "bundle_validation":
            errors.extend(self._pre_validate_bundle(data))
        elif validation_type == "workflow_validation":
            errors.extend(self._pre_validate_workflow(data))
        elif validation_type == "configuration_validation":
            errors.extend(self._pre_validate_configuration(data))
        elif validation_type == "governance_validation":
            errors.extend(self._pre_validate_governance(data))
        
        # Calculate preliminary score
        score = 100.0 if not errors else max(0.0, 50.0 - len(errors) * 10)
        
        return ValidationResult(
            passed=len(errors) == 0,
            score=score,
            errors=errors,
            warnings=warnings,
            suggestions=suggestions,
            execution_time_ms=(time.time() - start_time) * 1000,
            validation_type=validation_type,
            confidence=0.8
        )
    
    def _pre_validate_bundle(self, data: Dict[str, Any]) -> List[str]:
        """Pre-validate bundle data structure."""
        errors = []
        rules = self.validation_rules["bundle_validation"]
        
        # Check required fields
        for field in rules["required_fields"]:
            if field not in data:
                errors.append(f"Missing required field: {field}")
        
        # Validate version format
        if "version" in data:
            import re
            if not re.match(rules["version_pattern"], str(data["version"])):
                errors.append(f"Invalid version format: {data['version']}")
        
        # Check bundle type
        if "type" in data and data["type"] not in rules["allowed_types"]:
            errors.append(f"Invalid bundle type: {data['type']}")
        
        return errors
    
    def _pre_validate_workflow(self, data: Dict[str, Any]) -> List[str]:
        """Pre-validate workflow data structure."""
        errors = []
        rules = self.validation_rules["workflow_validation"]
        
        # Check required fields
        for field in rules["required_fields"]:
            if field not in data:
                errors.append(f"Missing required workflow field: {field}")
        
        # Validate steps structure
        if "steps" in data:
            if not isinstance(data["steps"], list) or len(data["steps"]) == 0:
                errors.append("Workflow must have at least one step")
        
        return errors
    
    def _pre_validate_configuration(self, data: Dict[str, Any]) -> List[str]:
        """Pre-validate configuration data."""
        errors = []
        
        # Basic structure validation
        if not isinstance(data, dict):
            errors.append("Configuration must be a valid object")
        
        return errors
    
    def _pre_validate_governance(self, data: Dict[str, Any]) -> List[str]:
        """Pre-validate governance data."""
        errors = []
        
        # Check governance-specific requirements
        if "workflow_type" in data:
            if data["workflow_type"] not in ["bundle_approval", "voting", "compliance_review"]:
                errors.append(f"Invalid governance workflow type: {data['workflow_type']}")
        
        return errors
    
    def validate_with_retry(self, data: Dict[str, Any], validation_type: str) -> ValidationResult:
        """Main validation method with intelligent retry logic and caching."""
        self.performance_metrics["total_validations"] += 1
        
        # Check cache first
        cached_result = self.cache.get(data)
        if cached_result:
            self.performance_metrics["cached_validations"] += 1
            return cached_result
        
        # Pre-validation check
        pre_result = self.pre_validate(data, validation_type)
        if not pre_result.passed:
            return pre_result
        
        # Main validation with retry logic
        for attempt in range(3):  # Max 3 attempts
            try:
                result = self._perform_validation(data, validation_type, attempt)
                
                if result.passed:
                    self.performance_metrics["successful_validations"] += 1
                    if attempt > 0:
                        self.performance_metrics["retry_successes"] += 1
                    
                    # Cache successful result
                    self.cache.set(data, result)
                    self._record_validation_history(data, validation_type, result, attempt)
                    return result
                
                # If validation failed, determine retry strategy
                if attempt < 2:  # Not the last attempt
                    error_type = self._classify_error(result.errors)
                    if self._should_retry(error_type, attempt):
                        delay = self._calculate_retry_delay(error_type, attempt)
                        time.sleep(delay)
                        continue
                
                # Last attempt or non-retryable error
                self._record_validation_history(data, validation_type, result, attempt)
                return result
                
            except Exception as e:
                if attempt == 2:  # Last attempt
                    return ValidationResult(
                        passed=False,
                        score=0.0,
                        errors=[f"Validation exception: {str(e)}"],
                        warnings=[],
                        suggestions=["Check input data format and system resources"],
                        execution_time_ms=0.0,
                        validation_type=validation_type,
                        confidence=1.0
                    )
                
                # Wait before retry
                time.sleep(0.5 * (2 ** attempt))
        
        # Fallback return (should never reach here)
        return ValidationResult(
            passed=False,
            score=0.0,
            errors=["Validation failed after all retry attempts"],
            warnings=[],
            suggestions=["Check system resources and input data"],
            execution_time_ms=0.0,
            validation_type=validation_type,
            confidence=1.0
        )
    
    def _perform_validation(self, data: Dict[str, Any], validation_type: str, attempt: int) -> ValidationResult:
        """Perform the actual validation logic."""
        start_time = time.time()
        errors = []
        warnings = []
        suggestions = []
        
        try:
            # Type-specific validation
            if validation_type == "bundle_validation":
                result = self._validate_bundle(data)
            elif validation_type == "workflow_validation":
                result = self._validate_workflow(data)
            elif validation_type == "configuration_validation":
                result = self._validate_configuration(data)
            elif validation_type == "governance_validation":
                result = self._validate_governance(data)
            else:
                result = self._validate_generic(data)
            
            errors.extend(result.get("errors", []))
            warnings.extend(result.get("warnings", []))
            suggestions.extend(result.get("suggestions", []))
            
            # Calculate score based on errors and warnings
            score = self._calculate_validation_score(errors, warnings, data)
            
            # Determine if validation passed
            passed = len(errors) == 0 and score >= 70.0
            
            return ValidationResult(
                passed=passed,
                score=score,
                errors=errors,
                warnings=warnings,
                suggestions=suggestions,
                execution_time_ms=(time.time() - start_time) * 1000,
                validation_type=validation_type,
                confidence=0.9 if passed else 0.7
            )
            
        except Exception as e:
            return ValidationResult(
                passed=False,
                score=0.0,
                errors=[f"Validation error: {str(e)}"],
                warnings=[],
                suggestions=["Review input data and validation requirements"],
                execution_time_ms=(time.time() - start_time) * 1000,
                validation_type=validation_type,
                confidence=1.0
            )
    
    def _validate_bundle(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Enhanced bundle validation logic."""
        errors = []
        warnings = []
        suggestions = []
        
        # Detailed validation logic
        if "manifest" in data:
            manifest = data["manifest"]
            if not isinstance(manifest, dict):
                errors.append("Bundle manifest must be a valid object")
            else:
                # Validate manifest structure
                if "entry_point" not in manifest:
                    warnings.append("Bundle manifest missing entry_point")
                    suggestions.append("Add entry_point to manifest for better execution control")
        
        # Security validation
        if "dependencies" in data:
            for dep in data["dependencies"]:
                if not isinstance(dep, dict) or "name" not in dep:
                    errors.append(f"Invalid dependency format: {dep}")
        
        return {"errors": errors, "warnings": warnings, "suggestions": suggestions}
    
    def _validate_workflow(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Enhanced workflow validation logic."""
        errors = []
        warnings = []
        suggestions = []
        
        # Validate workflow steps
        if "steps" in data:
            for i, step in enumerate(data["steps"]):
                if not isinstance(step, dict):
                    errors.append(f"Step {i} must be a valid object")
                    continue
                
                if "action" not in step:
                    errors.append(f"Step {i} missing required 'action' field")
                
                # Check for circular dependencies
                if "depends_on" in step:
                    if i in step["depends_on"]:
                        errors.append(f"Step {i} has circular dependency on itself")
        
        return {"errors": errors, "warnings": warnings, "suggestions": suggestions}
    
    def _validate_configuration(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Enhanced configuration validation logic."""
        errors = []
        warnings = []
        suggestions = []
        
        # Environment-specific validation
        if "environment" in data:
            env = data["environment"]
            if "production" in env and not env.get("security_enabled", False):
                warnings.append("Production environment should have security enabled")
                suggestions.append("Enable security features for production deployment")
        
        return {"errors": errors, "warnings": warnings, "suggestions": suggestions}
    
    def _validate_governance(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Enhanced governance validation logic."""
        errors = []
        warnings = []
        suggestions = []
        
        # Governance workflow validation
        if "workflow_type" in data:
            workflow_type = data["workflow_type"]
            
            if workflow_type == "bundle_approval":
                if "reviewers" not in data or len(data["reviewers"]) < 2:
                    errors.append("Bundle approval requires at least 2 reviewers")
                
                if "signatures" not in data or len(data["signatures"]) < 3:
                    errors.append("Bundle approval requires at least 3 signatures")
        
        return {"errors": errors, "warnings": warnings, "suggestions": suggestions}
    
    def _validate_generic(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Generic validation for unknown types."""
        errors = []
        warnings = []
        suggestions = []
        
        # Basic structure validation
        if not data:
            errors.append("Empty validation data")
        elif not isinstance(data, dict):
            errors.append("Validation data must be a valid object")
        
        return {"errors": errors, "warnings": warnings, "suggestions": suggestions}
    
    def _calculate_validation_score(self, errors: List[str], warnings: List[str], data: Dict[str, Any]) -> float:
        """Calculate intelligent validation score based on multiple factors."""
        base_score = 100.0
        
        # Deduct points for errors (major impact)
        base_score -= len(errors) * 15.0
        
        # Deduct points for warnings (minor impact)
        base_score -= len(warnings) * 5.0
        
        # Bonus points for good practices
        if isinstance(data, dict):
            if "version" in data:
                base_score += 5.0
            if "description" in data:
                base_score += 3.0
            if "tags" in data:
                base_score += 2.0
        
        return max(0.0, min(100.0, base_score))
    
    def _classify_error(self, errors: List[str]) -> str:
        """Classify error type for retry strategy selection."""
        error_text = " ".join(errors).lower()
        
        if "timeout" in error_text or "connection" in error_text:
            return "network_timeout"
        elif "resource" in error_text or "unavailable" in error_text:
            return "resource_unavailable"
        elif "dependency" in error_text or "missing" in error_text:
            return "dependency_failure"
        else:
            return "validation_error"
    
    def _should_retry(self, error_type: str, attempt: int) -> bool:
        """Determine if validation should be retried based on error type and attempt."""
        strategy = self.retry_strategies.get(error_type, self.retry_strategies["validation_error"])
        return attempt < strategy["max_retries"]
    
    def _calculate_retry_delay(self, error_type: str, attempt: int) -> float:
        """Calculate delay before retry with exponential backoff and jitter."""
        strategy = self.retry_strategies.get(error_type, self.retry_strategies["validation_error"])
        
        delay = strategy["base_delay"]
        
        if strategy["exponential_backoff"]:
            delay *= (2 ** attempt)
        
        if strategy["jitter"]:
            import random
            delay += random.uniform(0, delay * 0.1)
        
        return delay
    
    def _record_validation_history(self, data: Dict[str, Any], validation_type: str, result: ValidationResult, attempts: int):
        """Record validation history for analytics and improvement."""
        history_entry = {
            "timestamp": datetime.now().isoformat(),
            "validation_type": validation_type,
            "passed": result.passed,
            "score": result.score,
            "execution_time_ms": result.execution_time_ms,
            "attempts": attempts + 1,
            "error_count": len(result.errors),
            "warning_count": len(result.warnings)
        }
        
        self.validation_history.append(history_entry)
        
        # Keep only last 1000 entries
        if len(self.validation_history) > 1000:
            self.validation_history = self.validation_history[-1000:]
    
    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get validation engine performance metrics."""
        total = self.performance_metrics["total_validations"]
        success_rate = (self.performance_metrics["successful_validations"] / total * 100) if total > 0 else 0
        cache_hit_rate = (self.performance_metrics["cached_validations"] / total * 100) if total > 0 else 0
        
        return {
            "total_validations": total,
            "success_rate_percent": success_rate,
            "cache_hit_rate_percent": cache_hit_rate,
            "retry_successes": self.performance_metrics["retry_successes"],
            "validation_history_entries": len(self.validation_history)
        }
    
    def get_validation_analytics(self) -> Dict[str, Any]:
        """Get detailed validation analytics and insights."""
        if not self.validation_history:
            return {"message": "No validation history available"}
        
        # Calculate analytics from history
        total_validations = len(self.validation_history)
        passed_validations = sum(1 for entry in self.validation_history if entry["passed"])
        
        avg_execution_time = sum(entry["execution_time_ms"] for entry in self.validation_history) / total_validations
        avg_score = sum(entry["score"] for entry in self.validation_history) / total_validations
        
        # Error analysis
        error_counts = [entry["error_count"] for entry in self.validation_history]
        avg_errors = sum(error_counts) / len(error_counts)
        
        return {
            "total_validations": total_validations,
            "success_rate_percent": (passed_validations / total_validations) * 100,
            "average_execution_time_ms": avg_execution_time,
            "average_validation_score": avg_score,
            "average_errors_per_validation": avg_errors,
            "cache_performance": {
                "hit_rate_percent": self.get_performance_metrics()["cache_hit_rate_percent"],
                "cache_size": len(self.cache.cache)
            }
        }

# Singleton instance
validation_engine = EnhancedValidationEngine()