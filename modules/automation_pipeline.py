"""
Automation Pipeline Module for Abraham
Chains multi-platform triggers for advanced workflow automation
"""

import json
import email
import re
from datetime import datetime
from typing import Dict, Any, List, Optional
import logging
import os

logger = logging.getLogger(__name__)

class AutomationPipeline:
    """Advanced automation pipeline with email parsing and workflow chaining"""
    
    def __init__(self):
        self.pipeline_log = "logs/automation_pipeline.json"
        self.parsed_emails = "data/parsed_emails.json"
        os.makedirs("logs", exist_ok=True)
        os.makedirs("data", exist_ok=True)
    
    def parse_po_email(self, email_content: str) -> Dict[str, Any]:
        """Parse Purchase Order emails into structured data"""
        try:
            # Parse email structure
            msg = email.message_from_string(email_content)
            
            subject = msg.get('Subject', '')
            sender = msg.get('From', '')
            date = msg.get('Date', '')
            
            # Extract email body
            body = ""
            if msg.is_multipart():
                for part in msg.walk():
                    if part.get_content_type() == "text/plain":
                        payload = part.get_payload()
                        if isinstance(payload, bytes):
                            body = payload.decode('utf-8', errors='ignore')
                        else:
                            body = str(payload)
                        break
            else:
                payload = msg.get_payload()
                if isinstance(payload, bytes):
                    body = payload.decode('utf-8', errors='ignore')
                else:
                    body = str(payload)
            
            # Extract PO-specific information using regex patterns
            po_data = self._extract_po_details(subject, body)
            
            parsed_result = {
                "timestamp": datetime.now().isoformat(),
                "subject": subject,
                "sender": sender,
                "date": date,
                "po_details": po_data,
                "raw_body": body[:500],  # First 500 chars for reference
                "status": "parsed"
            }
            
            self._log_pipeline_event("email_parsed", parsed_result)
            return parsed_result
            
        except Exception as e:
            error_result = {
                "timestamp": datetime.now().isoformat(),
                "error": str(e),
                "status": "parse_failed"
            }
            self._log_pipeline_event("email_parse_error", error_result)
            return error_result
    
    def _extract_po_details(self, subject: str, body: str) -> Dict[str, Any]:
        """Extract PO details using pattern matching"""
        po_details = {}
        
        # Common PO patterns
        po_patterns = {
            'po_number': r'(?:PO|Purchase Order|Order)\s*#?\s*:?\s*([A-Z0-9\-]+)',
            'amount': r'(?:Total|Amount|Cost)\s*:?\s*\$?\s*([\d,]+\.?\d*)',
            'vendor': r'(?:Vendor|Supplier|From)\s*:?\s*([A-Za-z\s&]+)',
            'due_date': r'(?:Due|Delivery|Ship)\s*(?:Date|By)\s*:?\s*([\d\/\-]+)',
            'item_count': r'(?:Items?|Qty|Quantity)\s*:?\s*(\d+)'
        }
        
        # Search in both subject and body
        full_text = f"{subject} {body}"
        
        for field, pattern in po_patterns.items():
            match = re.search(pattern, full_text, re.IGNORECASE)
            if match:
                po_details[field] = match.group(1).strip()
        
        # Extract line items (simplified)
        line_items = self._extract_line_items(body)
        if line_items:
            po_details['line_items'] = line_items
        
        return po_details
    
    def _extract_line_items(self, body: str) -> List[Dict[str, str]]:
        """Extract line items from email body"""
        items = []
        
        # Look for table-like structures or lists
        lines = body.split('\n')
        
        for line in lines:
            # Simple pattern for item lines (quantity, description, price)
            item_pattern = r'(\d+)\s+(.+?)\s+\$?([\d,]+\.?\d*)'
            match = re.search(item_pattern, line)
            
            if match:
                items.append({
                    'quantity': match.group(1),
                    'description': match.group(2).strip(),
                    'price': match.group(3)
                })
                
                # Limit to prevent excessive extraction
                if len(items) >= 10:
                    break
        
        return items
    
    def create_workflow_chain(self, trigger_type: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Create and execute workflow chain based on trigger"""
        chain_id = f"chain_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        workflow_chain = {
            "chain_id": chain_id,
            "trigger_type": trigger_type,
            "started_at": datetime.now().isoformat(),
            "steps": [],
            "status": "running"
        }
        
        try:
            if trigger_type == "po_email":
                workflow_chain["steps"] = self._execute_po_workflow(data)
            elif trigger_type == "clickup_update":
                workflow_chain["steps"] = self._execute_clickup_workflow(data)
            elif trigger_type == "github_event":
                workflow_chain["steps"] = self._execute_github_workflow(data)
            
            workflow_chain["status"] = "completed"
            workflow_chain["completed_at"] = datetime.now().isoformat()
            
        except Exception as e:
            workflow_chain["status"] = "failed"
            workflow_chain["error"] = str(e)
            workflow_chain["failed_at"] = datetime.now().isoformat()
        
        self._log_pipeline_event("workflow_chain", workflow_chain)
        return workflow_chain
    
    def _execute_po_workflow(self, po_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Execute PO-specific workflow steps"""
        steps = []
        
        # Step 1: Validate PO data
        steps.append({
            "step": "validate_po",
            "timestamp": datetime.now().isoformat(),
            "result": "valid" if po_data.get('po_details', {}).get('po_number') else "invalid"
        })
        
        # Step 2: Create tracking entry
        steps.append({
            "step": "create_tracking",
            "timestamp": datetime.now().isoformat(),
            "tracking_id": f"track_{po_data.get('po_details', {}).get('po_number', 'unknown')}"
        })
        
        # Step 3: Send notifications
        steps.append({
            "step": "send_notifications",
            "timestamp": datetime.now().isoformat(),
            "notifications_sent": ["email", "dashboard"]
        })
        
        return steps
    
    def _execute_clickup_workflow(self, task_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Execute ClickUp-triggered workflow steps"""
        steps = []
        
        steps.append({
            "step": "process_task_update",
            "timestamp": datetime.now().isoformat(),
            "task_id": task_data.get('task_id'),
            "action": "processed"
        })
        
        return steps
    
    def _execute_github_workflow(self, github_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Execute GitHub-triggered workflow steps"""
        steps = []
        
        steps.append({
            "step": "process_github_event",
            "timestamp": datetime.now().isoformat(),
            "repo": github_data.get('repo'),
            "action": "processed"
        })
        
        return steps
    
    def _log_pipeline_event(self, event_type: str, data: Dict[str, Any]):
        """Log pipeline events"""
        try:
            log_entry = {
                "timestamp": datetime.now().isoformat(),
                "event_type": event_type,
                "data": data
            }
            
            with open(self.pipeline_log, 'a') as f:
                json.dump(log_entry, f)
                f.write('\n')
                
        except Exception as e:
            logger.error(f"Failed to log pipeline event: {str(e)}")
    
    def get_pipeline_stats(self) -> Dict[str, Any]:
        """Get pipeline performance statistics"""
        try:
            stats = {
                "total_events": 0,
                "successful_chains": 0,
                "failed_chains": 0,
                "emails_parsed": 0,
                "last_activity": None
            }
            
            if os.path.exists(self.pipeline_log):
                with open(self.pipeline_log, 'r') as f:
                    for line in f:
                        try:
                            entry = json.loads(line.strip())
                            stats["total_events"] += 1
                            
                            if entry.get("event_type") == "workflow_chain":
                                if entry.get("data", {}).get("status") == "completed":
                                    stats["successful_chains"] += 1
                                elif entry.get("data", {}).get("status") == "failed":
                                    stats["failed_chains"] += 1
                            elif entry.get("event_type") == "email_parsed":
                                stats["emails_parsed"] += 1
                            
                            stats["last_activity"] = entry.get("timestamp")
                            
                        except json.JSONDecodeError:
                            continue
            
            return stats
            
        except Exception as e:
            logger.error(f"Failed to get pipeline stats: {str(e)}")
            return {"error": str(e)}

# Initialize pipeline
automation_pipeline = AutomationPipeline()