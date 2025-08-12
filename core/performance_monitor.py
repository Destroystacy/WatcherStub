#!/usr/bin/env python3
"""
Enhanced Performance Monitoring System with Real-time Analytics and Predictive Insights
"""

import time
import threading
import psutil
import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
import sqlite3
from collections import deque, defaultdict

@dataclass
class PerformanceMetric:
    """Performance metric data point."""
    timestamp: datetime
    metric_type: str
    value: float
    unit: str
    source: str
    metadata: Dict[str, Any]

class PerformanceThresholds:
    """Performance threshold configuration."""
    
    def __init__(self):
        self.thresholds = {
            "cpu_usage": {"warning": 70.0, "critical": 90.0},
            "memory_usage": {"warning": 80.0, "critical": 95.0},
            "disk_usage": {"warning": 85.0, "critical": 95.0},
            "api_response_time": {"warning": 200.0, "critical": 500.0},
            "validation_failure_rate": {"warning": 25.0, "critical": 50.0},
            "cache_hit_rate": {"warning": 50.0, "critical": 30.0}
        }
    
    def get_threshold(self, metric_type: str, level: str) -> float:
        """Get threshold value for metric type and level."""
        return self.thresholds.get(metric_type, {}).get(level, 100.0)
    
    def check_threshold(self, metric_type: str, value: float) -> str:
        """Check which threshold level the value exceeds."""
        thresholds = self.thresholds.get(metric_type, {})
        if value >= thresholds.get("critical", 100.0):
            return "critical"
        elif value >= thresholds.get("warning", 100.0):
            return "warning"
        else:
            return "normal"

class PerformanceAnalyzer:
    """Advanced performance analysis with trend detection."""
    
    def __init__(self, window_size: int = 100):
        self.window_size = window_size
        self.metric_history: Dict[str, deque] = defaultdict(lambda: deque(maxlen=window_size))
        self.trend_cache: Dict[str, Dict[str, Any]] = {}
        self.anomaly_detector = AnomalyDetector()
    
    def add_metric(self, metric: PerformanceMetric):
        """Add metric to analysis window."""
        self.metric_history[metric.metric_type].append({
            "timestamp": metric.timestamp,
            "value": metric.value,
            "metadata": metric.metadata
        })
        
        # Update trend analysis
        self._update_trend_analysis(metric.metric_type)
    
    def _update_trend_analysis(self, metric_type: str):
        """Update trend analysis for metric type."""
        history = list(self.metric_history[metric_type])
        if len(history) < 10:  # Need at least 10 data points
            return
        
        values = [point["value"] for point in history]
        timestamps = [point["timestamp"] for point in history]
        
        # Calculate trend
        trend = self._calculate_trend(values)
        
        # Calculate moving averages
        short_ma = sum(values[-5:]) / min(5, len(values))
        long_ma = sum(values[-20:]) / min(20, len(values))
        
        # Detect patterns
        pattern = self._detect_pattern(values)
        
        # Check for anomalies
        anomalies = self.anomaly_detector.detect_anomalies(values)
        
        self.trend_cache[metric_type] = {
            "trend": trend,
            "short_moving_average": short_ma,
            "long_moving_average": long_ma,
            "pattern": pattern,
            "anomalies": anomalies,
            "variance": self._calculate_variance(values),
            "last_updated": datetime.now()
        }
    
    def _calculate_trend(self, values: List[float]) -> str:
        """Calculate trend direction from values."""
        if len(values) < 5:
            return "insufficient_data"
        
        recent = values[-5:]
        older = values[-10:-5] if len(values) >= 10 else values[:-5]
        
        if not older:
            return "insufficient_data"
        
        recent_avg = sum(recent) / len(recent)
        older_avg = sum(older) / len(older)
        
        change_percent = ((recent_avg - older_avg) / older_avg) * 100
        
        if change_percent > 10:
            return "increasing"
        elif change_percent < -10:
            return "decreasing"
        else:
            return "stable"
    
    def _detect_pattern(self, values: List[float]) -> str:
        """Detect patterns in metric values."""
        if len(values) < 20:
            return "insufficient_data"
        
        # Simple pattern detection
        recent_values = values[-10:]
        variance = self._calculate_variance(recent_values)
        
        if variance < 0.1:
            return "steady"
        elif self._is_oscillating(values):
            return "oscillating"
        elif self._is_spike_pattern(values):
            return "spiky"
        else:
            return "irregular"
    
    def _calculate_variance(self, values: List[float]) -> float:
        """Calculate variance of values."""
        if len(values) < 2:
            return 0.0
        
        mean = sum(values) / len(values)
        variance = sum((x - mean) ** 2 for x in values) / len(values)
        return variance
    
    def _is_oscillating(self, values: List[float]) -> bool:
        """Check if values show oscillating pattern."""
        if len(values) < 6:
            return False
        
        # Count direction changes
        direction_changes = 0
        for i in range(2, len(values)):
            if (values[i] - values[i-1]) * (values[i-1] - values[i-2]) < 0:
                direction_changes += 1
        
        return direction_changes > len(values) * 0.3
    
    def _is_spike_pattern(self, values: List[float]) -> bool:
        """Check if values show spike pattern."""
        if len(values) < 5:
            return False
        
        mean = sum(values) / len(values)
        std_dev = (self._calculate_variance(values)) ** 0.5
        
        spikes = sum(1 for v in values if abs(v - mean) > 2 * std_dev)
        return spikes > len(values) * 0.1
    
    def get_analysis(self, metric_type: str) -> Dict[str, Any]:
        """Get analysis for specific metric type."""
        return self.trend_cache.get(metric_type, {})
    
    def get_insights(self) -> Dict[str, Any]:
        """Get performance insights and recommendations."""
        insights = {
            "critical_metrics": [],
            "trending_up": [],
            "trending_down": [],
            "anomalies": [],
            "recommendations": []
        }
        
        for metric_type, analysis in self.trend_cache.items():
            if analysis.get("trend") == "increasing":
                insights["trending_up"].append(metric_type)
            elif analysis.get("trend") == "decreasing":
                insights["trending_down"].append(metric_type)
            
            if analysis.get("anomalies"):
                insights["anomalies"].append({
                    "metric": metric_type,
                    "anomaly_count": len(analysis["anomalies"])
                })
        
        # Generate recommendations
        insights["recommendations"] = self._generate_recommendations(insights)
        
        return insights
    
    def _generate_recommendations(self, insights: Dict[str, Any]) -> List[str]:
        """Generate performance recommendations based on insights."""
        recommendations = []
        
        if "cpu_usage" in insights["trending_up"]:
            recommendations.append("Consider optimizing CPU-intensive operations or scaling resources")
        
        if "memory_usage" in insights["trending_up"]:
            recommendations.append("Review memory usage patterns and consider garbage collection optimization")
        
        if "api_response_time" in insights["trending_up"]:
            recommendations.append("Investigate API performance bottlenecks and consider caching")
        
        if insights["anomalies"]:
            recommendations.append("Investigate recent anomalies for potential system issues")
        
        return recommendations

class AnomalyDetector:
    """Simple anomaly detection using statistical methods."""
    
    def detect_anomalies(self, values: List[float], threshold: float = 2.0) -> List[int]:
        """Detect anomalies using standard deviation method."""
        if len(values) < 10:
            return []
        
        mean = sum(values) / len(values)
        std_dev = (sum((x - mean) ** 2 for x in values) / len(values)) ** 0.5
        
        anomalies = []
        for i, value in enumerate(values):
            if abs(value - mean) > threshold * std_dev:
                anomalies.append(i)
        
        return anomalies

class EnhancedPerformanceMonitor:
    """Enhanced performance monitoring with real-time analytics."""
    
    def __init__(self, collection_interval: int = 30):
        self.collection_interval = collection_interval
        self.thresholds = PerformanceThresholds()
        self.analyzer = PerformanceAnalyzer()
        self.alerts = []
        self.is_monitoring = False
        
        # Persistent storage
        self.db_path = Path("cache/performance_monitor.db")
        self.db_path.parent.mkdir(exist_ok=True)
        self._init_database()
        
        # Monitoring thread
        self.monitor_thread = None
        self.stop_event = threading.Event()
    
    def _init_database(self):
        """Initialize SQLite database for persistent storage."""
        self.conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self.conn.execute('''
            CREATE TABLE IF NOT EXISTS performance_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp REAL,
                metric_type TEXT,
                value REAL,
                unit TEXT,
                source TEXT,
                metadata TEXT
            )
        ''')
        
        self.conn.execute('''
            CREATE TABLE IF NOT EXISTS performance_alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp REAL,
                metric_type TEXT,
                value REAL,
                threshold_level TEXT,
                message TEXT,
                resolved BOOLEAN DEFAULT FALSE
            )
        ''')
        
        self.conn.execute('''
            CREATE INDEX IF NOT EXISTS idx_timestamp ON performance_metrics(timestamp)
        ''')
        
        self.conn.execute('''
            CREATE INDEX IF NOT EXISTS idx_metric_type ON performance_metrics(metric_type)
        ''')
        
        self.conn.commit()
    
    def start_monitoring(self):
        """Start real-time performance monitoring."""
        if self.is_monitoring:
            return
        
        self.is_monitoring = True
        self.stop_event.clear()
        self.monitor_thread = threading.Thread(target=self._monitoring_loop, daemon=True)
        self.monitor_thread.start()
    
    def stop_monitoring(self):
        """Stop performance monitoring."""
        self.is_monitoring = False
        self.stop_event.set()
        if self.monitor_thread:
            self.monitor_thread.join(timeout=5)
    
    def _monitoring_loop(self):
        """Main monitoring loop."""
        while not self.stop_event.wait(self.collection_interval):
            try:
                self._collect_system_metrics()
                self._collect_application_metrics()
                self._check_thresholds()
                self._cleanup_old_data()
            except Exception as e:
                self._log_error(f"Monitoring error: {e}")
    
    def _collect_system_metrics(self):
        """Collect system performance metrics."""
        timestamp = datetime.now()
        
        # CPU metrics
        cpu_percent = psutil.cpu_percent(interval=1)
        self._record_metric(PerformanceMetric(
            timestamp=timestamp,
            metric_type="cpu_usage",
            value=cpu_percent,
            unit="percent",
            source="psutil",
            metadata={"cores": psutil.cpu_count()}
        ))
        
        # Memory metrics
        memory = psutil.virtual_memory()
        self._record_metric(PerformanceMetric(
            timestamp=timestamp,
            metric_type="memory_usage",
            value=memory.percent,
            unit="percent",
            source="psutil",
            metadata={"total_gb": memory.total / (1024**3)}
        ))
        
        # Disk metrics
        disk = psutil.disk_usage('/')
        disk_percent = (disk.used / disk.total) * 100
        self._record_metric(PerformanceMetric(
            timestamp=timestamp,
            metric_type="disk_usage",
            value=disk_percent,
            unit="percent",
            source="psutil",
            metadata={"total_gb": disk.total / (1024**3)}
        ))
        
        # Network metrics
        network = psutil.net_io_counters()
        self._record_metric(PerformanceMetric(
            timestamp=timestamp,
            metric_type="network_bytes_sent",
            value=network.bytes_sent,
            unit="bytes",
            source="psutil",
            metadata={}
        ))
        
        self._record_metric(PerformanceMetric(
            timestamp=timestamp,
            metric_type="network_bytes_recv",
            value=network.bytes_recv,
            unit="bytes",
            source="psutil",
            metadata={}
        ))
    
    def _collect_application_metrics(self):
        """Collect application-specific metrics."""
        # This would integrate with validation engine and cache system
        # For now, simulate with placeholder metrics
        timestamp = datetime.now()
        
        try:
            # Import validation engine metrics if available
            from core.validation_engine import validation_engine
            metrics = validation_engine.get_performance_metrics()
            
            if metrics.get("total_validations", 0) > 0:
                success_rate = metrics.get("success_rate_percent", 0)
                self._record_metric(PerformanceMetric(
                    timestamp=timestamp,
                    metric_type="validation_success_rate",
                    value=success_rate,
                    unit="percent",
                    source="validation_engine",
                    metadata={"total_validations": metrics.get("total_validations", 0)}
                ))
                
                cache_hit_rate = metrics.get("cache_hit_rate_percent", 0)
                self._record_metric(PerformanceMetric(
                    timestamp=timestamp,
                    metric_type="validation_cache_hit_rate",
                    value=cache_hit_rate,
                    unit="percent",
                    source="validation_engine",
                    metadata={}
                ))
        except ImportError:
            pass
        
        try:
            # Import database cache metrics if available
            from core.database_cache import database_cache
            cache_info = database_cache.get_cache_info()
            
            hit_rate = cache_info["statistics"].get("hit_rate_percent", 0)
            self._record_metric(PerformanceMetric(
                timestamp=timestamp,
                metric_type="database_cache_hit_rate",
                value=hit_rate,
                unit="percent",
                source="database_cache",
                metadata=cache_info["statistics"]
            ))
        except ImportError:
            pass
    
    def _record_metric(self, metric: PerformanceMetric):
        """Record metric to database and analyzer."""
        # Add to analyzer
        self.analyzer.add_metric(metric)
        
        # Store in database
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT INTO performance_metrics 
            (timestamp, metric_type, value, unit, source, metadata)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            metric.timestamp.timestamp(),
            metric.metric_type,
            metric.value,
            metric.unit,
            metric.source,
            json.dumps(metric.metadata)
        ))
        self.conn.commit()
    
    def _check_thresholds(self):
        """Check metrics against thresholds and generate alerts."""
        for metric_type, analysis in self.analyzer.trend_cache.items():
            recent_history = list(self.analyzer.metric_history[metric_type])
            if not recent_history:
                continue
            
            latest_value = recent_history[-1]["value"]
            threshold_level = self.thresholds.check_threshold(metric_type, latest_value)
            
            if threshold_level in ["warning", "critical"]:
                self._create_alert(metric_type, latest_value, threshold_level)
    
    def _create_alert(self, metric_type: str, value: float, level: str):
        """Create performance alert."""
        timestamp = datetime.now()
        message = f"{metric_type} is at {level} level: {value:.2f}"
        
        # Store alert in database
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT INTO performance_alerts 
            (timestamp, metric_type, value, threshold_level, message)
            VALUES (?, ?, ?, ?, ?)
        ''', (timestamp.timestamp(), metric_type, value, level, message))
        self.conn.commit()
        
        # Add to in-memory alerts
        alert = {
            "timestamp": timestamp.isoformat(),
            "metric_type": metric_type,
            "value": value,
            "level": level,
            "message": message
        }
        self.alerts.append(alert)
        
        # Keep only last 100 alerts in memory
        self.alerts = self.alerts[-100:]
    
    def _cleanup_old_data(self):
        """Clean up old performance data."""
        # Keep only last 7 days of data
        cutoff_time = datetime.now() - timedelta(days=7)
        cursor = self.conn.cursor()
        cursor.execute('DELETE FROM performance_metrics WHERE timestamp < ?', (cutoff_time.timestamp(),))
        cursor.execute('DELETE FROM performance_alerts WHERE timestamp < ?', (cutoff_time.timestamp(),))
        self.conn.commit()
    
    def _log_error(self, message: str):
        """Log monitoring errors."""
        print(f"Performance Monitor Error: {message}")
    
    def get_current_metrics(self) -> Dict[str, Any]:
        """Get current performance metrics snapshot."""
        metrics = {}
        
        # Get latest metrics from each type
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT metric_type, value, unit, timestamp, metadata
            FROM performance_metrics 
            WHERE timestamp > ?
            ORDER BY timestamp DESC
        ''', ((datetime.now() - timedelta(minutes=5)).timestamp(),))
        
        for row in cursor.fetchall():
            metric_type, value, unit, timestamp, metadata = row
            metrics[metric_type] = {
                "value": value,
                "unit": unit,
                "timestamp": datetime.fromtimestamp(timestamp).isoformat(),
                "metadata": json.loads(metadata)
            }
        
        return metrics
    
    def get_historical_data(self, metric_type: str, hours: int = 24) -> List[Dict[str, Any]]:
        """Get historical data for specific metric."""
        cutoff_time = datetime.now() - timedelta(hours=hours)
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT timestamp, value, metadata
            FROM performance_metrics 
            WHERE metric_type = ? AND timestamp > ?
            ORDER BY timestamp ASC
        ''', (metric_type, cutoff_time.timestamp()))
        
        return [{
            "timestamp": datetime.fromtimestamp(row[0]).isoformat(),
            "value": row[1],
            "metadata": json.loads(row[2])
        } for row in cursor.fetchall()]
    
    def get_performance_insights(self) -> Dict[str, Any]:
        """Get comprehensive performance insights."""
        insights = self.analyzer.get_insights()
        
        # Add alert information
        recent_alerts = [alert for alert in self.alerts 
                        if datetime.fromisoformat(alert["timestamp"]) > datetime.now() - timedelta(hours=24)]
        
        insights["recent_alerts"] = recent_alerts
        insights["alert_summary"] = {
            "critical": len([a for a in recent_alerts if a["level"] == "critical"]),
            "warning": len([a for a in recent_alerts if a["level"] == "warning"])
        }
        
        return insights
    
    def get_health_score(self) -> Dict[str, Any]:
        """Calculate overall system health score."""
        current_metrics = self.get_current_metrics()
        
        scores = []
        details = {}
        
        # CPU health (lower is better)
        if "cpu_usage" in current_metrics:
            cpu_value = current_metrics["cpu_usage"]["value"]
            cpu_score = max(0, 100 - cpu_value)
            scores.append(cpu_score)
            details["cpu"] = {"score": cpu_score, "value": cpu_value}
        
        # Memory health (lower is better)
        if "memory_usage" in current_metrics:
            memory_value = current_metrics["memory_usage"]["value"]
            memory_score = max(0, 100 - memory_value)
            scores.append(memory_score)
            details["memory"] = {"score": memory_score, "value": memory_value}
        
        # Cache performance (higher is better)
        cache_metrics = [m for m in current_metrics.keys() if "cache_hit_rate" in m]
        if cache_metrics:
            cache_scores = [current_metrics[m]["value"] for m in cache_metrics]
            avg_cache_score = sum(cache_scores) / len(cache_scores)
            scores.append(avg_cache_score)
            details["cache"] = {"score": avg_cache_score, "metrics": cache_metrics}
        
        # Calculate overall health score
        overall_score = sum(scores) / len(scores) if scores else 50
        
        # Determine health status
        if overall_score >= 90:
            status = "excellent"
        elif overall_score >= 75:
            status = "good"
        elif overall_score >= 60:
            status = "warning"
        else:
            status = "critical"
        
        return {
            "overall_score": overall_score,
            "status": status,
            "component_scores": details,
            "last_updated": datetime.now().isoformat()
        }

# Singleton instance
performance_monitor = EnhancedPerformanceMonitor()

# Auto-start monitoring
performance_monitor.start_monitoring()