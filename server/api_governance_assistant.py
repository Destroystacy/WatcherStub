#!/usr/bin/env python3
"""
Governance Assistant API endpoints for contextual AI assistance in governance workflows.
"""

from flask import Blueprint, jsonify, request
from datetime import datetime
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

from core.governance_assistant import governance_assistant

# Create blueprint
governance_assistant_bp = Blueprint('governance_assistant', __name__, url_prefix='/api/governance-assistant')

@governance_assistant_bp.route('/analyze', methods=['POST'])
def analyze_workflow():
    """Analyze governance workflow and provide contextual insights."""
    try:
        workflow_data = request.get_json() or {}
        
        # Perform comprehensive analysis
        analysis = governance_assistant.analyze_governance_context(workflow_data)
        
        return jsonify({
            "status": "success",
            "timestamp": datetime.now().isoformat(),
            "analysis": analysis
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Workflow analysis failed: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@governance_assistant_bp.route('/decision-support', methods=['POST'])
def provide_decision_support():
    """Provide AI-powered decision support for governance choices."""
    try:
        decision_context = request.get_json() or {}
        
        # Generate decision support
        support = governance_assistant.provide_decision_support(decision_context)
        
        return jsonify({
            "status": "success",
            "timestamp": datetime.now().isoformat(),
            "decision_support": support
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Decision support failed: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@governance_assistant_bp.route('/help', methods=['GET', 'POST'])
def get_contextual_help():
    """Get contextual help and guidance for governance questions."""
    try:
        if request.method == 'POST':
            data = request.get_json() or {}
            query = data.get('query', '')
            context = data.get('context', {})
        else:
            query = request.args.get('query', '')
            context = {}
        
        # Provide contextual help
        help_response = governance_assistant.get_contextual_help(query, context)
        
        return jsonify({
            "status": "success",
            "help": help_response
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Help request failed: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@governance_assistant_bp.route('/templates/<workflow_type>', methods=['GET'])
def get_workflow_template(workflow_type):
    """Get workflow template for specific governance process."""
    try:
        template = governance_assistant.generate_workflow_templates(workflow_type)
        
        return jsonify({
            "status": "success",
            "workflow_type": workflow_type,
            "template": template,
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Template generation failed: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@governance_assistant_bp.route('/compliance-check', methods=['POST'])
def check_compliance():
    """Check workflow compliance against governance policies."""
    try:
        workflow_data = request.get_json() or {}
        
        # Extract compliance check from analysis
        analysis = governance_assistant.analyze_governance_context(workflow_data)
        compliance_status = analysis.get('compliance_status', {})
        
        return jsonify({
            "status": "success",
            "compliance": compliance_status,
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Compliance check failed: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@governance_assistant_bp.route('/recommendations', methods=['POST'])
def get_recommendations():
    """Get AI-powered recommendations for governance workflows."""
    try:
        workflow_data = request.get_json() or {}
        
        # Extract recommendations from analysis
        analysis = governance_assistant.analyze_governance_context(workflow_data)
        recommendations = analysis.get('recommended_actions', [])
        
        return jsonify({
            "status": "success",
            "recommendations": recommendations,
            "total_recommendations": len(recommendations),
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Recommendation generation failed: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@governance_assistant_bp.route('/chat', methods=['POST'])
def governance_chat():
    """Interactive chat interface for governance assistance."""
    try:
        data = request.get_json() or {}
        message = data.get('message', '')
        context = data.get('context', {})
        conversation_history = data.get('history', [])
        
        # Simple response generation based on message content
        response = _generate_chat_response(message, context, conversation_history)
        
        return jsonify({
            "status": "success",
            "response": response,
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Chat request failed: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@governance_assistant_bp.route('/status', methods=['GET'])
def get_assistant_status():
    """Get governance assistant status and capabilities."""
    try:
        status = {
            "assistant_version": "1.0.0",
            "capabilities": [
                "workflow_analysis",
                "decision_support", 
                "compliance_checking",
                "recommendation_generation",
                "contextual_help",
                "template_generation",
                "interactive_chat"
            ],
            "supported_workflows": [
                "bundle_approval",
                "voting",
                "compliance_review",
                "risk_assessment",
                "stakeholder_management"
            ],
            "active_sessions": 0,
            "last_updated": datetime.now().isoformat()
        }
        
        return jsonify({
            "status": "success",
            "assistant_status": status
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Status check failed: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

def _generate_chat_response(message: str, context: dict, history: list) -> dict:
    """Generate intelligent chat response for governance queries."""
    message_lower = message.lower()
    
    # Intent recognition
    if any(word in message_lower for word in ['help', 'how', 'what', '?']):
        intent = 'help_request'
    elif any(word in message_lower for word in ['approve', 'approval', 'sign']):
        intent = 'approval_query'
    elif any(word in message_lower for word in ['vote', 'voting', 'ballot']):
        intent = 'voting_query'
    elif any(word in message_lower for word in ['compliance', 'policy', 'rule']):
        intent = 'compliance_query'
    elif any(word in message_lower for word in ['risk', 'danger', 'threat']):
        intent = 'risk_query'
    else:
        intent = 'general_query'
    
    # Generate response based on intent
    responses = {
        'help_request': {
            "text": "I can help you with governance workflows, compliance checks, approval processes, and decision support. What specific area would you like assistance with?",
            "suggestions": [
                "Check workflow compliance",
                "Get approval recommendations", 
                "Review voting requirements",
                "Analyze workflow risks"
            ]
        },
        'approval_query': {
            "text": "For approval workflows, I can help check compliance requirements, verify signatures, and recommend next steps. Would you like me to analyze a specific approval process?",
            "suggestions": [
                "Check approval requirements",
                "Verify signature compliance",
                "Review approval timeline",
                "Get approval recommendations"
            ]
        },
        'voting_query': {
            "text": "I can assist with voting processes including quorum verification, approval thresholds, and timeline management. What voting workflow do you need help with?",
            "suggestions": [
                "Check quorum status",
                "Verify voting compliance",
                "Review voting timeline",
                "Analyze voting results"
            ]
        },
        'compliance_query': {
            "text": "I can help ensure your workflows meet compliance requirements, check policy adherence, and identify potential violations. What compliance area should we review?",
            "suggestions": [
                "Run compliance scan",
                "Check policy adherence",
                "Review audit requirements",
                "Generate compliance report"
            ]
        },
        'risk_query': {
            "text": "I can analyze workflow risks, assess impact levels, and recommend mitigation strategies. Would you like me to perform a risk assessment?",
            "suggestions": [
                "Perform risk assessment",
                "Analyze impact levels",
                "Review mitigation options",
                "Generate risk report"
            ]
        },
        'general_query': {
            "text": "I'm here to assist with all aspects of governance workflows. I can provide analysis, recommendations, compliance checks, and decision support.",
            "suggestions": [
                "Analyze current workflow",
                "Get recommendations",
                "Check compliance status",
                "Provide decision support"
            ]
        }
    }
    
    response = responses.get(intent, responses['general_query'])
    response["intent"] = intent
    response["context_aware"] = bool(context)
    
    return response