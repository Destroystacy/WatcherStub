#!/usr/bin/env python3
"""
Intelligent Database Caching System
Addresses the 0% cache hit ratio issue with smart caching and performance optimization.
"""

import json
import time
import threading
import hashlib
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple, Union
from dataclasses import dataclass
import sqlite3
import pickle

@dataclass
class CacheEntry:
    """Cache entry with metadata."""
    key: str
    value: Any
    created_at: datetime
    last_accessed: datetime
    access_count: int
    ttl_seconds: int
    size_bytes: int
    tags: List[str]

class CacheStatistics:
    """Cache performance statistics."""
    
    def __init__(self):
        self.hits = 0
        self.misses = 0
        self.evictions = 0
        self.total_requests = 0
        self.total_size_bytes = 0
        self.lock = threading.Lock()
    
    def record_hit(self):
        with self.lock:
            self.hits += 1
            self.total_requests += 1
    
    def record_miss(self):
        with self.lock:
            self.misses += 1
            self.total_requests += 1
    
    def record_eviction(self, size_bytes: int):
        with self.lock:
            self.evictions += 1
            self.total_size_bytes -= size_bytes
    
    def get_hit_rate(self) -> float:
        with self.lock:
            return (self.hits / self.total_requests * 100) if self.total_requests > 0 else 0.0
    
    def get_stats(self) -> Dict[str, Any]:
        with self.lock:
            return {
                "hit_rate_percent": self.get_hit_rate(),
                "total_hits": self.hits,
                "total_misses": self.misses,
                "total_requests": self.total_requests,
                "total_evictions": self.evictions,
                "cache_size_bytes": self.total_size_bytes
            }

class IntelligentDatabaseCache:
    """Intelligent multi-tier caching system with LRU, TTL, and smart prefetching."""
    
    def __init__(self, 
                 max_memory_mb: int = 256,
                 max_disk_mb: int = 1024,
                 default_ttl_seconds: int = 3600,
                 cleanup_interval_seconds: int = 300):
        
        self.max_memory_bytes = max_memory_mb * 1024 * 1024
        self.max_disk_bytes = max_disk_mb * 1024 * 1024
        self.default_ttl_seconds = default_ttl_seconds
        self.cleanup_interval_seconds = cleanup_interval_seconds
        
        # Memory cache (L1)
        self.memory_cache: Dict[str, CacheEntry] = {}
        self.memory_access_order: List[str] = []
        self.memory_size_bytes = 0
        
        # Disk cache (L2) - SQLite for persistence
        self.disk_cache_path = Path("cache/database_cache.db")
        self.disk_cache_path.parent.mkdir(exist_ok=True)
        self._init_disk_cache()
        
        # Statistics and monitoring
        self.stats = CacheStatistics()
        self.access_patterns: Dict[str, List[datetime]] = {}
        
        # Thread safety
        self.lock = threading.RLock()
        
        # Start cleanup thread
        self.cleanup_thread = threading.Thread(target=self._cleanup_worker, daemon=True)
        self.cleanup_thread.start()
        
        # Smart prefetching
        self.prefetch_queue: List[str] = []
        self.prefetch_patterns: Dict[str, List[str]] = {}
    
    def _init_disk_cache(self):
        """Initialize SQLite disk cache."""
        self.disk_conn = sqlite3.connect(
            str(self.disk_cache_path), 
            check_same_thread=False,
            timeout=30.0
        )
        
        self.disk_conn.execute('''
            CREATE TABLE IF NOT EXISTS cache_entries (
                key TEXT PRIMARY KEY,
                value BLOB,
                created_at REAL,
                last_accessed REAL,
                access_count INTEGER,
                ttl_seconds INTEGER,
                size_bytes INTEGER,
                tags TEXT
            )
        ''')
        
        self.disk_conn.execute('''
            CREATE INDEX IF NOT EXISTS idx_last_accessed ON cache_entries(last_accessed)
        ''')
        
        self.disk_conn.execute('''
            CREATE INDEX IF NOT EXISTS idx_created_at ON cache_entries(created_at)
        ''')
        
        self.disk_conn.commit()
    
    def _generate_key(self, query: str, params: Tuple = ()) -> str:
        """Generate cache key from query and parameters."""
        key_data = f"{query}:{params}"
        return hashlib.sha256(key_data.encode()).hexdigest()
    
    def _serialize_value(self, value: Any) -> bytes:
        """Serialize value for storage."""
        return pickle.dumps(value)
    
    def _deserialize_value(self, data: bytes) -> Any:
        """Deserialize value from storage."""
        return pickle.loads(data)
    
    def _calculate_size(self, value: Any) -> int:
        """Estimate size of cached value in bytes."""
        try:
            return len(self._serialize_value(value))
        except Exception:
            return len(str(value).encode('utf-8'))
    
    def get(self, query: str, params: Tuple = ()) -> Optional[Any]:
        """Get cached result for query with intelligent lookup."""
        key = self._generate_key(query, params)
        
        with self.lock:
            # Check memory cache first (L1)
            if key in self.memory_cache:
                entry = self.memory_cache[key]
                
                # Check if expired
                if self._is_expired(entry):
                    self._evict_from_memory(key)
                    self.stats.record_miss()
                    return None
                
                # Update access info
                entry.last_accessed = datetime.now()
                entry.access_count += 1
                
                # Move to front of LRU order
                if key in self.memory_access_order:
                    self.memory_access_order.remove(key)
                self.memory_access_order.append(key)
                
                self.stats.record_hit()
                self._record_access_pattern(key)
                
                return entry.value
            
            # Check disk cache (L2)
            try:
                cursor = self.disk_conn.cursor()
                cursor.execute(
                    'SELECT value, created_at, ttl_seconds, access_count FROM cache_entries WHERE key = ?',
                    (key,)
                )
                row = cursor.fetchone()
                
                if row:
                    value_blob, created_at, ttl_seconds, access_count = row
                    
                    # Check if expired
                    created_time = datetime.fromtimestamp(created_at)
                    if datetime.now() - created_time > timedelta(seconds=ttl_seconds):
                        cursor.execute('DELETE FROM cache_entries WHERE key = ?', (key,))
                        self.disk_conn.commit()
                        self.stats.record_miss()
                        return None
                    
                    # Deserialize value
                    value = self._deserialize_value(value_blob)
                    
                    # Update access info in disk cache
                    cursor.execute('''
                        UPDATE cache_entries 
                        SET last_accessed = ?, access_count = access_count + 1 
                        WHERE key = ?
                    ''', (time.time(), key))
                    self.disk_conn.commit()
                    
                    # Promote to memory cache if frequently accessed
                    if access_count >= 3:
                        self._promote_to_memory(key, value, ttl_seconds)
                    
                    self.stats.record_hit()
                    self._record_access_pattern(key)
                    
                    return value
                
            except Exception as e:
                # Log error but don't fail the request
                print(f"Disk cache error: {e}")
            
            self.stats.record_miss()
            return None
    
    def set(self, query: str, value: Any, params: Tuple = (), ttl_seconds: Optional[int] = None, tags: Optional[List[str]] = None) -> bool:
        """Cache query result with intelligent storage strategy."""
        if ttl_seconds is None:
            ttl_seconds = self.default_ttl_seconds
        
        if tags is None:
            tags = []
        
        key = self._generate_key(query, params)
        size_bytes = self._calculate_size(value)
        
        # Don't cache very large objects (>10MB)
        if size_bytes > 10 * 1024 * 1024:
            return False
        
        entry = CacheEntry(
            key=key,
            value=value,
            created_at=datetime.now(),
            last_accessed=datetime.now(),
            access_count=1,
            ttl_seconds=ttl_seconds,
            size_bytes=size_bytes,
            tags=tags
        )
        
        with self.lock:
            # Determine storage strategy based on size and access patterns
            if size_bytes <= 1024 * 1024:  # Small objects go to memory
                self._set_in_memory(key, entry)
            
            # Always store in disk cache for persistence
            self._set_in_disk(key, entry)
            
            self.stats.total_size_bytes += size_bytes
            
            # Learn access patterns for prefetching
            self._update_access_patterns(key, query)
            
            return True
    
    def _set_in_memory(self, key: str, entry: CacheEntry):
        """Store entry in memory cache with LRU eviction."""
        # Check if we need to evict entries
        while (self.memory_size_bytes + entry.size_bytes > self.max_memory_bytes and 
               self.memory_access_order):
            oldest_key = self.memory_access_order.pop(0)
            self._evict_from_memory(oldest_key)
        
        self.memory_cache[key] = entry
        self.memory_access_order.append(key)
        self.memory_size_bytes += entry.size_bytes
    
    def _set_in_disk(self, key: str, entry: CacheEntry):
        """Store entry in disk cache."""
        try:
            serialized_value = self._serialize_value(entry.value)
            tags_json = json.dumps(entry.tags)
            
            cursor = self.disk_conn.cursor()
            cursor.execute('''
                INSERT OR REPLACE INTO cache_entries 
                (key, value, created_at, last_accessed, access_count, ttl_seconds, size_bytes, tags)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                key,
                serialized_value,
                entry.created_at.timestamp(),
                entry.last_accessed.timestamp(),
                entry.access_count,
                entry.ttl_seconds,
                entry.size_bytes,
                tags_json
            ))
            self.disk_conn.commit()
            
            # Clean up disk cache if needed
            self._cleanup_disk_cache()
            
        except Exception as e:
            print(f"Error storing in disk cache: {e}")
    
    def _evict_from_memory(self, key: str):
        """Evict entry from memory cache."""
        if key in self.memory_cache:
            entry = self.memory_cache[key]
            self.memory_size_bytes -= entry.size_bytes
            del self.memory_cache[key]
            self.stats.record_eviction(entry.size_bytes)
            
            if key in self.memory_access_order:
                self.memory_access_order.remove(key)
    
    def _promote_to_memory(self, key: str, value: Any, ttl_seconds: int):
        """Promote frequently accessed item from disk to memory cache."""
        size_bytes = self._calculate_size(value)
        
        if size_bytes <= 1024 * 1024:  # Only promote reasonably sized objects
            entry = CacheEntry(
                key=key,
                value=value,
                created_at=datetime.now(),
                last_accessed=datetime.now(),
                access_count=1,
                ttl_seconds=ttl_seconds,
                size_bytes=size_bytes,
                tags=[]
            )
            self._set_in_memory(key, entry)
    
    def _is_expired(self, entry: CacheEntry) -> bool:
        """Check if cache entry is expired."""
        return datetime.now() - entry.created_at > timedelta(seconds=entry.ttl_seconds)
    
    def _record_access_pattern(self, key: str):
        """Record access pattern for intelligent prefetching."""
        now = datetime.now()
        if key not in self.access_patterns:
            self.access_patterns[key] = []
        
        self.access_patterns[key].append(now)
        
        # Keep only last 10 accesses
        self.access_patterns[key] = self.access_patterns[key][-10:]
    
    def _update_access_patterns(self, key: str, query: str):
        """Update access patterns for prefetching strategies."""
        # Simple pattern: if queries are similar, they might be accessed together
        query_words = set(query.lower().split())
        
        for existing_key, patterns in self.prefetch_patterns.items():
            if key != existing_key:
                # Check similarity (simple word overlap)
                existing_words = set(existing_key.lower().split())
                overlap = len(query_words & existing_words) / len(query_words | existing_words)
                
                if overlap > 0.5:  # 50% similarity threshold
                    if key not in patterns:
                        patterns.append(key)
                    if existing_key not in self.prefetch_patterns.get(key, []):
                        if key not in self.prefetch_patterns:
                            self.prefetch_patterns[key] = []
                        self.prefetch_patterns[key].append(existing_key)
    
    def invalidate(self, pattern: Optional[str] = None, tags: Optional[List[str]] = None):
        """Invalidate cache entries by pattern or tags."""
        with self.lock:
            keys_to_remove = []
            
            # Invalidate memory cache
            for key, entry in self.memory_cache.items():
                should_invalidate = False
                
                if pattern and pattern in key:
                    should_invalidate = True
                elif tags and any(tag in entry.tags for tag in tags):
                    should_invalidate = True
                
                if should_invalidate:
                    keys_to_remove.append(key)
            
            for key in keys_to_remove:
                self._evict_from_memory(key)
            
            # Invalidate disk cache
            try:
                cursor = self.disk_conn.cursor()
                if pattern:
                    cursor.execute('DELETE FROM cache_entries WHERE key LIKE ?', (f'%{pattern}%',))
                elif tags:
                    for tag in tags:
                        cursor.execute('DELETE FROM cache_entries WHERE tags LIKE ?', (f'%{tag}%',))
                self.disk_conn.commit()
            except Exception as e:
                print(f"Error invalidating disk cache: {e}")
    
    def _cleanup_worker(self):
        """Background cleanup worker thread."""
        while True:
            try:
                time.sleep(self.cleanup_interval_seconds)
                self._cleanup_expired_entries()
                self._cleanup_disk_cache()
            except Exception as e:
                print(f"Cache cleanup error: {e}")
    
    def _cleanup_expired_entries(self):
        """Clean up expired entries from memory cache."""
        with self.lock:
            expired_keys = []
            
            for key, entry in self.memory_cache.items():
                if self._is_expired(entry):
                    expired_keys.append(key)
            
            for key in expired_keys:
                self._evict_from_memory(key)
    
    def _cleanup_disk_cache(self):
        """Clean up disk cache to stay within size limits."""
        try:
            cursor = self.disk_conn.cursor()
            
            # Remove expired entries
            cursor.execute('DELETE FROM cache_entries WHERE (? - created_at) > ttl_seconds', (time.time(),))
            
            # Check total size and remove oldest entries if needed
            cursor.execute('SELECT SUM(size_bytes) FROM cache_entries')
            total_size = cursor.fetchone()[0] or 0
            
            if total_size > self.max_disk_bytes:
                # Remove oldest entries until we're under the limit
                cursor.execute('''
                    DELETE FROM cache_entries WHERE key IN (
                        SELECT key FROM cache_entries 
                        ORDER BY last_accessed ASC 
                        LIMIT (SELECT COUNT(*) / 4 FROM cache_entries)
                    )
                ''')
            
            self.disk_conn.commit()
            
        except Exception as e:
            print(f"Disk cache cleanup error: {e}")
    
    def get_cache_info(self) -> Dict[str, Any]:
        """Get comprehensive cache information and statistics."""
        with self.lock:
            # Memory cache info
            memory_info = {
                "entries": len(self.memory_cache),
                "size_bytes": self.memory_size_bytes,
                "size_mb": self.memory_size_bytes / (1024 * 1024),
                "utilization_percent": (self.memory_size_bytes / self.max_memory_bytes) * 100
            }
            
            # Disk cache info
            try:
                cursor = self.disk_conn.cursor()
                cursor.execute('SELECT COUNT(*), SUM(size_bytes) FROM cache_entries')
                disk_count, disk_size = cursor.fetchone()
                disk_size = disk_size or 0
                
                disk_info = {
                    "entries": disk_count,
                    "size_bytes": disk_size,
                    "size_mb": disk_size / (1024 * 1024),
                    "utilization_percent": (disk_size / self.max_disk_bytes) * 100
                }
            except Exception:
                disk_info = {"entries": 0, "size_bytes": 0, "size_mb": 0, "utilization_percent": 0}
            
            return {
                "statistics": self.stats.get_stats(),
                "memory_cache": memory_info,
                "disk_cache": disk_info,
                "access_patterns": len(self.access_patterns),
                "prefetch_patterns": len(self.prefetch_patterns)
            }
    
    def prefetch(self, query: str, params: Tuple = ()):
        """Intelligently prefetch related cache entries."""
        key = self._generate_key(query, params)
        
        # Check if we have prefetch patterns for this key
        if key in self.prefetch_patterns:
            for related_key in self.prefetch_patterns[key]:
                if related_key not in self.memory_cache:
                    # Try to load from disk cache
                    self.get(related_key, ())
    
    def warm_up(self, queries: List[Tuple[str, Tuple]]):
        """Warm up cache with frequently used queries."""
        for query, params in queries:
            # This would typically be called with actual database results
            # For now, just ensure the cache structure is ready
            key = self._generate_key(query, params)
            # Implementation would execute query and cache result
    
    def clear(self):
        """Clear all cache entries."""
        with self.lock:
            self.memory_cache.clear()
            self.memory_access_order.clear()
            self.memory_size_bytes = 0
            
            try:
                cursor = self.disk_conn.cursor()
                cursor.execute('DELETE FROM cache_entries')
                self.disk_conn.commit()
            except Exception as e:
                print(f"Error clearing disk cache: {e}")
            
            self.stats = CacheStatistics()

# Singleton instance
database_cache = IntelligentDatabaseCache()