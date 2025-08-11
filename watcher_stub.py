"""
Core watcher implementation for the orchestration system.
Provides the fundamental watching and triggering capabilities.
"""

import time
import threading
from typing import Callable, Optional
from datetime import datetime

class Watcher:
    """
    Core watcher class that monitors for trigger conditions at specified intervals.
    Supports both blocking and non-blocking execution modes.
    """
    
    def __init__(self, check_fn: Callable[[], bool], interval: int = 30):
        """
        Initialize the watcher.
        
        Args:
            check_fn: Function that returns True when trigger conditions are met
            interval: Check interval in seconds
        """
        self.check_fn = check_fn
        self.interval = interval
        self.running = False
        self.thread: Optional[threading.Thread] = None
        self.last_check: Optional[datetime] = None
        self.check_count = 0
        
    def start(self):
        """Start the watcher in blocking mode."""
        self.running = True
        self.last_check = datetime.now()
        
        print(f"Watcher started with {self.interval}s interval")
        
        try:
            while self.running:
                try:
                    self.check_count += 1
                    self.last_check = datetime.now()
                    
                    # Execute the check function
                    result = self.check_fn()
                    
                    if result:
                        print(f"Check {self.check_count}: Trigger conditions met at {self.last_check}")
                    
                    # Wait for the next interval
                    time.sleep(self.interval)
                    
                except KeyboardInterrupt:
                    print("\nWatcher interrupted by user")
                    break
                except Exception as e:
                    print(f"Error during check cycle: {e}")
                    time.sleep(self.interval)
                    
        finally:
            self.stop()
    
    def start_async(self):
        """Start the watcher in non-blocking mode."""
        if self.thread and self.thread.is_alive():
            return
            
        self.running = True
        self.thread = threading.Thread(target=self._run_loop, daemon=True)
        self.thread.start()
        
    def _run_loop(self):
        """Internal run loop for async execution."""
        self.last_check = datetime.now()
        
        while self.running:
            try:
                self.check_count += 1
                self.last_check = datetime.now()
                
                result = self.check_fn()
                
                if result:
                    print(f"Async check {self.check_count}: Trigger conditions met at {self.last_check}")
                
                time.sleep(self.interval)
                
            except Exception as e:
                print(f"Error in async check cycle: {e}")
                time.sleep(self.interval)
    
    def stop(self):
        """Stop the watcher."""
        self.running = False
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=5.0)
        print("Watcher stopped")
    
    def get_status(self) -> dict:
        """Get current watcher status."""
        return {
            "running": self.running,
            "interval": self.interval,
            "last_check": self.last_check.isoformat() if self.last_check else None,
            "check_count": self.check_count,
            "thread_active": self.thread.is_alive() if self.thread else False
        }
