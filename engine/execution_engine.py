"""
Enterprise Execution Engine with Circuit Breakers, Retries, and Observability
Implements the battle-tested patterns from the peer review
"""

import json
import time
import hashlib
import random
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional, Callable
import logging
from contextlib import contextmanager
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)

class ExecutionStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    TIMEOUT = "timeout"
    CIRCUIT_OPEN = "circuit_open"

class SideEffectType(Enum):
    NETWORK = "network"
    FS = "fs"
    DB = "db"
    EMAIL = "email"
    EXEC = "exec"

@dataclass
class ExecutionResult:
    status: ExecutionStatus
    output: Dict[str, Any]
    duration_ms: int
    attempt: int
    error: Optional[str] = None
    idempotency_token: Optional[str] = None

class CircuitBreaker:
    """Circuit breaker implementation for side effects."""
    
    def __init__(self, failure_threshold: int = 5, recovery_timeout: int = 60):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.failure_count = 0
        self.last_failure_time = None
        self.state = "CLOSED"  # CLOSED, OPEN, HALF_OPEN
    
    def is_open(self) -> bool:
        if self.state == "OPEN":
            if self.last_failure_time and (time.time() - self.last_failure_time) > self.recovery_timeout:
                self.state = "HALF_OPEN"
                return False
            return True
        return False
    
    def record_success(self):
        self.failure_count = 0
        self.state = "CLOSED"
    
    def record_failure(self):
        self.failure_count += 1
        self.last_failure_time = time.time()
        if self.failure_count >= self.failure_threshold:
            self.state = "OPEN"

class IdempotencyCache:
    """Simple in-memory cache for idempotency tokens."""
    
    def __init__(self, max_size: int = 10000):
        self.cache = {}
        self.max_size = max_size
    
    def get(self, token: str) -> Optional[Any]:
        return self.cache.get(token)
    
    def put(self, token: str, result: Any):
        if len(self.cache) >= self.max_size:
            # Simple LRU - remove oldest
            oldest_key = next(iter(self.cache))
            del self.cache[oldest_key]
        self.cache[token] = result
    
    def has(self, token: str) -> bool:
        return token in self.cache

class AuditLogger:
    """Append-only audit logger with integrity verification."""
    
    def __init__(self, log_path: str = "logs/audit.jsonl"):
        self.log_path = Path(log_path)
        self.log_path.parent.mkdir(exist_ok=True)
        self.merkle_root = None
    
    def log_event(self, event_type: str, **data):
        """Log an event with integrity hash."""
        event = {
            "timestamp": datetime.now().isoformat(),
            "event_type": event_type,
            "data": data,
            "sequence": self._get_next_sequence()
        }
        
        # Add integrity hash
        event_json = json.dumps(event, sort_keys=True)
        event_hash = hashlib.sha256(event_json.encode()).hexdigest()
        event["hash"] = event_hash
        
        # Write to log
        with open(self.log_path, 'a') as f:
            f.write(json.dumps(event) + '\n')
        
        # Update merkle root (simplified)
        self._update_merkle_root(event_hash)
    
    def _get_next_sequence(self) -> int:
        """Get next sequence number."""
        if not self.log_path.exists():
            return 1
        
        with open(self.log_path, 'r') as f:
            lines = f.readlines()
            if not lines:
                return 1
            
            try:
                last_event = json.loads(lines[-1])
                return last_event.get("sequence", 0) + 1
            except:
                return 1
    
    def _update_merkle_root(self, event_hash: str):
        """Update merkle root (simplified implementation)."""
        if self.merkle_root is None:
            self.merkle_root = event_hash
        else:
            combined = self.merkle_root + event_hash
            self.merkle_root = hashlib.sha256(combined.encode()).hexdigest()

class ExecutionEngine:
    """Main execution engine with enterprise patterns."""
    
    def __init__(self):
        self.circuit_breakers = {effect: CircuitBreaker() for effect in SideEffectType}
        self.idempotency_cache = IdempotencyCache()
        self.audit_logger = AuditLogger()
        self.metrics = ExecutionMetrics()
    
    def run_module(self, module_config: Dict[str, Any], context: Dict[str, Any], payload: Dict[str, Any], run_id: str) -> ExecutionResult:
        """Execute a module with full enterprise patterns."""
        module_name = module_config.get("name", "unknown")
        timeout_ms = module_config.get("timeout_ms", 30000)
        max_retries = module_config.get("max_retries", 3)
        is_idempotent = module_config.get("idempotent", False)
        side_effects = module_config.get("side_effects", [])
        
        # Generate idempotency token
        payload_hash = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
        idempotency_token = f"{run_id}:{module_name}:{payload_hash}"
        
        # Check cache for idempotent operations
        if is_idempotent and self.idempotency_cache.has(idempotency_token):
            cached_result = self.idempotency_cache.get(idempotency_token)
            self.audit_logger.log_event("module_cache_hit", module=module_name, token=idempotency_token)
            return cached_result
        
        # Check circuit breakers
        for side_effect in side_effects:
            if side_effect in [e.value for e in SideEffectType]:
                breaker = self.circuit_breakers[SideEffectType(side_effect)]
                if breaker.is_open():
                    self.audit_logger.log_event("circuit_breaker_open", module=module_name, side_effect=side_effect)
                    return ExecutionResult(
                        status=ExecutionStatus.CIRCUIT_OPEN,
                        output={},
                        duration_ms=0,
                        attempt=0,
                        error=f"Circuit breaker open for {side_effect}"
                    )
        
        # Execute with retries
        attempt = 0
        start_time = time.time()
        
        while attempt <= max_retries:
            attempt += 1
            
            try:
                with self._timeout_guard(timeout_ms):
                    result = self._execute_module(module_config, context, payload)
                    
                    duration_ms = int((time.time() - start_time) * 1000)
                    
                    # Record success
                    for side_effect in side_effects:
                        if side_effect in [e.value for e in SideEffectType]:
                            self.circuit_breakers[SideEffectType(side_effect)].record_success()
                    
                    execution_result = ExecutionResult(
                        status=ExecutionStatus.SUCCESS,
                        output=result,
                        duration_ms=duration_ms,
                        attempt=attempt,
                        idempotency_token=idempotency_token
                    )
                    
                    # Cache if idempotent
                    if is_idempotent:
                        self.idempotency_cache.put(idempotency_token, execution_result)
                    
                    self.audit_logger.log_event("module_succeeded", 
                                              module=module_name, 
                                              attempt=attempt, 
                                              duration_ms=duration_ms,
                                              output_size=len(json.dumps(result)))
                    
                    self.metrics.record_success(module_name, duration_ms, attempt)
                    
                    return execution_result
                    
            except TransientError as e:
                if attempt <= max_retries:
                    backoff_ms = self._calculate_backoff(attempt)
                    self.audit_logger.log_event("module_retry", 
                                              module=module_name, 
                                              attempt=attempt, 
                                              error=str(e), 
                                              backoff_ms=backoff_ms)
                    time.sleep(backoff_ms / 1000)
                    continue
                else:
                    # Record circuit breaker failure
                    for side_effect in side_effects:
                        if side_effect in [e.value for e in SideEffectType]:
                            self.circuit_breakers[SideEffectType(side_effect)].record_failure()
                    
                    duration_ms = int((time.time() - start_time) * 1000)
                    self.audit_logger.log_event("module_failed", 
                                              module=module_name, 
                                              error=str(e), 
                                              attempt=attempt,
                                              duration_ms=duration_ms)
                    
                    self.metrics.record_failure(module_name, duration_ms, attempt)
                    
                    return ExecutionResult(
                        status=ExecutionStatus.FAILED,
                        output={},
                        duration_ms=duration_ms,
                        attempt=attempt,
                        error=str(e)
                    )
                    
            except FatalError as e:
                duration_ms = int((time.time() - start_time) * 1000)
                self.audit_logger.log_event("module_failed", 
                                          module=module_name, 
                                          error=str(e), 
                                          attempt=attempt,
                                          duration_ms=duration_ms)
                
                self.metrics.record_failure(module_name, duration_ms, attempt)
                
                return ExecutionResult(
                    status=ExecutionStatus.FAILED,
                    output={},
                    duration_ms=duration_ms,
                    attempt=attempt,
                    error=str(e)
                )
            
            except TimeoutError:
                duration_ms = int((time.time() - start_time) * 1000)
                self.audit_logger.log_event("module_timeout", 
                                          module=module_name, 
                                          timeout_ms=timeout_ms,
                                          attempt=attempt)
                
                self.metrics.record_timeout(module_name, duration_ms, attempt)
                
                return ExecutionResult(
                    status=ExecutionStatus.TIMEOUT,
                    output={},
                    duration_ms=duration_ms,
                    attempt=attempt,
                    error=f"Module timed out after {timeout_ms}ms"
                )
        
        # Should not reach here
        return ExecutionResult(
            status=ExecutionStatus.FAILED,
            output={},
            duration_ms=0,
            attempt=attempt,
            error="Unknown execution error"
        )
    
    def _execute_module(self, module_config: Dict[str, Any], context: Dict[str, Any], payload: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the actual module logic."""
        # This is a placeholder - in real implementation, this would:
        # 1. Load the module dynamically
        # 2. Call its main() function
        # 3. Return the results
        
        module_name = module_config.get("name", "unknown")
        
        # Simulate some processing time
        processing_time = random.uniform(0.1, 2.0)
        time.sleep(processing_time)
        
        # Simulate occasional failures for testing
        if random.random() < 0.1:  # 10% failure rate
            if random.random() < 0.7:  # 70% transient errors
                raise TransientError(f"Transient failure in {module_name}")
            else:
                raise FatalError(f"Fatal error in {module_name}")
        
        return {
            "status": "completed",
            "module": module_name,
            "processed_at": datetime.now().isoformat(),
            "input_size": len(json.dumps(payload)),
            "processing_time": processing_time
        }
    
    @contextmanager
    def _timeout_guard(self, timeout_ms: int):
        """Context manager for timeout enforcement."""
        # Simple timeout implementation
        # In production, you'd use signal.alarm or threading.Timer
        start_time = time.time()
        try:
            yield
        finally:
            elapsed_ms = (time.time() - start_time) * 1000
            if elapsed_ms > timeout_ms:
                raise TimeoutError(f"Operation exceeded {timeout_ms}ms timeout")
    
    def _calculate_backoff(self, attempt: int) -> int:
        """Calculate exponential backoff with jitter."""
        base_ms = 1000  # 1 second
        max_ms = 30000  # 30 seconds
        
        exponential = min(base_ms * (2 ** (attempt - 1)), max_ms)
        jitter = random.uniform(0.5, 1.5)
        
        return int(exponential * jitter)

class ExecutionMetrics:
    """Tracks execution metrics for monitoring."""
    
    def __init__(self):
        self.metrics = {}
    
    def record_success(self, module_name: str, duration_ms: int, attempts: int):
        self._ensure_module_metrics(module_name)
        self.metrics[module_name]["success_count"] += 1
        self.metrics[module_name]["total_duration_ms"] += duration_ms
        self.metrics[module_name]["total_attempts"] += attempts
    
    def record_failure(self, module_name: str, duration_ms: int, attempts: int):
        self._ensure_module_metrics(module_name)
        self.metrics[module_name]["failure_count"] += 1
        self.metrics[module_name]["total_duration_ms"] += duration_ms
        self.metrics[module_name]["total_attempts"] += attempts
    
    def record_timeout(self, module_name: str, duration_ms: int, attempts: int):
        self._ensure_module_metrics(module_name)
        self.metrics[module_name]["timeout_count"] += 1
        self.metrics[module_name]["total_duration_ms"] += duration_ms
        self.metrics[module_name]["total_attempts"] += attempts
    
    def _ensure_module_metrics(self, module_name: str):
        if module_name not in self.metrics:
            self.metrics[module_name] = {
                "success_count": 0,
                "failure_count": 0,
                "timeout_count": 0,
                "total_duration_ms": 0,
                "total_attempts": 0
            }
    
    def get_success_rate(self, module_name: str) -> float:
        if module_name not in self.metrics:
            return 0.0
        
        m = self.metrics[module_name]
        total = m["success_count"] + m["failure_count"] + m["timeout_count"]
        if total == 0:
            return 0.0
        
        return m["success_count"] / total
    
    def get_average_duration(self, module_name: str) -> float:
        if module_name not in self.metrics:
            return 0.0
        
        m = self.metrics[module_name]
        total_executions = m["success_count"] + m["failure_count"] + m["timeout_count"]
        if total_executions == 0:
            return 0.0
        
        return m["total_duration_ms"] / total_executions

# Custom exception classes
class TransientError(Exception):
    """Recoverable error that should trigger retry."""
    pass

class FatalError(Exception):
    """Non-recoverable error that should not be retried."""
    pass

# Factory function
def create_execution_engine() -> ExecutionEngine:
    """Create execution engine with default configuration."""
    return ExecutionEngine()