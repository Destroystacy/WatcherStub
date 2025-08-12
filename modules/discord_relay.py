"""
Discord Command Relay Module for Abraham
Handles real-time command processing and routing to task handlers
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, Any, Optional
import os

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DiscordCommandRelay:
    """Discord command processor with routing and error handling"""
    
    def __init__(self):
        self.commands = {}
        self.log_file = "logs/discord_commands.json"
        os.makedirs("logs", exist_ok=True)
    
    def register_command(self, command_name: str, handler):
        """Register a command handler"""
        self.commands[command_name] = handler
        logger.info(f"Registered command: {command_name}")
    
    async def process_command(self, command: str, details: str, user_id: str) -> Dict[str, Any]:
        """Process incoming command with error handling and logging"""
        timestamp = datetime.now().isoformat()
        
        try:
            if command not in self.commands:
                raise ValueError(f"Unknown command: {command}")
            
            # Execute command handler
            result = await self.commands[command](details, user_id)
            
            # Log success
            log_entry = {
                "timestamp": timestamp,
                "command": command,
                "user_id": user_id,
                "status": "success",
                "result": result
            }
            
            self._write_log(log_entry)
            return {"status": "success", "data": result}
            
        except Exception as e:
            # Log error with retry mechanism
            error_log = {
                "timestamp": timestamp,
                "command": command,
                "user_id": user_id,
                "status": "error",
                "error": str(e),
                "error_type": type(e).__name__
            }
            
            self._write_log(error_log)
            logger.error(f"Command failed: {command} - {str(e)}")
            
            return {
                "status": "error",
                "error": "Command execution failed",
                "timestamp": timestamp
            }
    
    def _write_log(self, log_entry: Dict[str, Any]):
        """Write log entry to file"""
        try:
            with open(self.log_file, 'a') as f:
                json.dump(log_entry, f)
                f.write('\n')
        except Exception as e:
            logger.error(f"Failed to write log: {str(e)}")

# Command handlers
async def start_task_handler(details: str, user_id: str) -> Dict[str, Any]:
    """Handler for start-task command"""
    # Placeholder for ClickUp integration
    task_id = f"task_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    return {
        "task_id": task_id,
        "details": details,
        "created_by": user_id,
        "status": "created"
    }

async def log_error_handler(error_code: str, user_id: str) -> Dict[str, Any]:
    """Handler for log-error command"""
    return {
        "error_code": error_code,
        "logged_by": user_id,
        "timestamp": datetime.now().isoformat()
    }

async def update_po_handler(po_id: str, user_id: str) -> Dict[str, Any]:
    """Handler for update-po command"""
    return {
        "po_id": po_id,
        "updated_by": user_id,
        "status": "updated"
    }

# Initialize relay
discord_relay = DiscordCommandRelay()

# Register default commands
discord_relay.register_command("start-task", start_task_handler)
discord_relay.register_command("log-error", log_error_handler)
discord_relay.register_command("update-po", update_po_handler)