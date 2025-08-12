#!/usr/bin/env python3
"""
Contextual AI Assistant for Governance Workflows
Provides intelligent assistance for governance decisions, bundle management, and compliance processes.
"""

import json
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional

class GovernanceAssistant:
    """Contextual AI assistant for governance workflow automation and decision support."""
    
    def __init__(self):
        self.context_cache = {}
        self.governance_history = []
        self.compliance_rules = self._load_compliance_rules()
        self.decision_patterns = self._load_decision_patterns()
        
    def _load_compliance_rules(self) -> Dict[str, Any]:
        """Load compliance rules and governance policies."""
        return {
            "bundle_approval": {
                "min_reviewers": 2,
                "required_signatures": 3,
                "max_approval_time_hours": 72,
                "security_scan_required": True,
                "compliance_check_required": True
            },
            "voting_policies": {
                "quorum_percentage": 60,
                "approval_threshold": 75,
                "voting_period_hours": 48,
                "emergency_voting_hours": 6
            },
            "risk_assessment": {
                "low_risk_auto_approve": True,
                "medium_risk_review_required": True,
                "high_risk_extended_review": True,
                "critical_risk_board_approval": True
            }
        }
    
    def _load_decision_patterns(self) -> Dict[str, Any]:
        """Load historical decision patterns for AI-assisted recommendations."""
        return {
            "approval_patterns": {
                "security_updates": {"auto_approve": True, "priority": "high"},
                "feature_additions": {"review_required": True, "priority": "medium"},
                "configuration_changes": {"peer_review": True, "priority": "low"},
                "emergency_patches": {"fast_track": True, "priority": "critical"}
            },
            "risk_indicators": {
                "database_changes": "high",
                "security_modifications": "critical",
                "ui_updates": "low",
                "documentation": "low",
                "performance_optimizations": "medium"
            }
        }
    
    def analyze_governance_context(self, workflow_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze current governance context and provide intelligent insights."""
        try:
            context = {
                "timestamp": datetime.now().isoformat(),
                "workflow_type": workflow_data.get("type", "unknown"),
                "complexity_score": self._calculate_complexity(workflow_data),
                "risk_assessment": self._assess_risk(workflow_data),
                "compliance_status": self._check_compliance(workflow_data),
                "recommended_actions": self._generate_recommendations(workflow_data),
                "stakeholder_analysis": self._analyze_stakeholders(workflow_data),
                "timeline_analysis": self._analyze_timeline(workflow_data)
            }
            
            return context
        except Exception as e:
            return {"error": f"Context analysis failed: {str(e)}"}
    
    def _calculate_complexity(self, workflow_data: Dict[str, Any]) -> int:
        """Calculate workflow complexity score (1-10)."""
        complexity_factors = {
            "number_of_changes": len(workflow_data.get("changes", [])),
            "affected_systems": len(workflow_data.get("affected_systems", [])),
            "security_impact": 1 if workflow_data.get("security_impact") else 0,
            "database_changes": 2 if workflow_data.get("database_changes") else 0,
            "external_dependencies": len(workflow_data.get("external_deps", []))
        }
        
        total_score = sum(complexity_factors.values())
        return min(10, max(1, total_score))
    
    def _assess_risk(self, workflow_data: Dict[str, Any]) -> Dict[str, Any]:
        """Assess risk level and provide risk analysis."""
        risk_factors = []
        risk_score = 0
        
        # Analyze change types
        changes = workflow_data.get("changes", [])
        for change in changes:
            change_type = change.get("type", "")
            if change_type in self.decision_patterns["risk_indicators"]:
                risk_level = self.decision_patterns["risk_indicators"][change_type]
                if risk_level == "critical":
                    risk_score += 4
                    risk_factors.append(f"Critical risk: {change_type}")
                elif risk_level == "high":
                    risk_score += 3
                    risk_factors.append(f"High risk: {change_type}")
                elif risk_level == "medium":
                    risk_score += 2
                    risk_factors.append(f"Medium risk: {change_type}")
                else:
                    risk_score += 1
        
        # Determine overall risk level
        if risk_score >= 10:
            risk_level = "critical"
        elif risk_score >= 6:
            risk_level = "high"
        elif risk_score >= 3:
            risk_level = "medium"
        else:
            risk_level = "low"
        
        return {
            "level": risk_level,
            "score": risk_score,
            "factors": risk_factors,
            "mitigation_required": risk_score >= 6
        }
    
    def _check_compliance(self, workflow_data: Dict[str, Any]) -> Dict[str, Any]:
        """Check compliance against governance policies."""
        compliance_status = {
            "overall_status": "compliant",
            "checks": [],
            "violations": [],
            "recommendations": []
        }
        
        # Check bundle approval requirements
        if workflow_data.get("type") == "bundle_approval":
            reviewers = len(workflow_data.get("reviewers", []))
            signatures = len(workflow_data.get("signatures", []))
            
            min_reviewers = self.compliance_rules["bundle_approval"]["min_reviewers"]
            required_sigs = self.compliance_rules["bundle_approval"]["required_signatures"]
            
            if reviewers < min_reviewers:
                compliance_status["violations"].append(
                    f"Insufficient reviewers: {reviewers}/{min_reviewers}"
                )
                compliance_status["overall_status"] = "non_compliant"
            
            if signatures < required_sigs:
                compliance_status["violations"].append(
                    f"Insufficient signatures: {signatures}/{required_sigs}"
                )
                compliance_status["overall_status"] = "non_compliant"
        
        # Check voting requirements
        if workflow_data.get("type") == "voting":
            votes_cast = workflow_data.get("votes_cast", 0)
            total_voters = workflow_data.get("total_voters", 1)
            approval_votes = workflow_data.get("approval_votes", 0)
            
            quorum = (votes_cast / total_voters) * 100
            approval_rate = (approval_votes / votes_cast) * 100 if votes_cast > 0 else 0
            
            required_quorum = self.compliance_rules["voting_policies"]["quorum_percentage"]
            required_approval = self.compliance_rules["voting_policies"]["approval_threshold"]
            
            if quorum < required_quorum:
                compliance_status["violations"].append(
                    f"Quorum not met: {quorum:.1f}%/{required_quorum}%"
                )
            
            if approval_rate < required_approval:
                compliance_status["violations"].append(
                    f"Approval threshold not met: {approval_rate:.1f}%/{required_approval}%"
                )
        
        return compliance_status
    
    def _generate_recommendations(self, workflow_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate AI-powered recommendations for governance workflows."""
        recommendations = []
        
        workflow_type = workflow_data.get("type", "")
        risk_level = self._assess_risk(workflow_data)["level"]
        
        # Risk-based recommendations
        if risk_level == "critical":
            recommendations.append({
                "type": "process",
                "priority": "high",
                "title": "Extended Review Required",
                "description": "Critical risk detected. Require board approval and extended review period.",
                "actions": [
                    "Schedule board review meeting",
                    "Extend review period to 5 business days",
                    "Require additional security audit",
                    "Document risk mitigation plan"
                ]
            })
        
        elif risk_level == "high":
            recommendations.append({
                "type": "process",
                "priority": "medium",
                "title": "Enhanced Review Process",
                "description": "High risk workflow requires additional oversight and validation.",
                "actions": [
                    "Add senior reviewer to approval chain",
                    "Require security team sign-off",
                    "Implement staged rollout plan",
                    "Schedule post-implementation review"
                ]
            })
        
        # Type-specific recommendations
        if workflow_type == "bundle_approval":
            if len(workflow_data.get("reviewers", [])) < 3:
                recommendations.append({
                    "type": "compliance",
                    "priority": "medium",
                    "title": "Add Additional Reviewers",
                    "description": "Consider adding more reviewers for better coverage and risk mitigation.",
                    "actions": [
                        "Invite domain expert reviewer",
                        "Add security team member",
                        "Include compliance officer if needed"
                    ]
                })
        
        # Performance recommendations
        if workflow_data.get("duration_hours", 0) > 48:
            recommendations.append({
                "type": "efficiency",
                "priority": "low",
                "title": "Optimize Workflow Duration",
                "description": "Workflow taking longer than expected. Consider process improvements.",
                "actions": [
                    "Implement parallel review processes",
                    "Use automated pre-screening",
                    "Set up notification automation",
                    "Create decision templates"
                ]
            })
        
        return recommendations
    
    def _analyze_stakeholders(self, workflow_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze stakeholder involvement and engagement."""
        stakeholders = workflow_data.get("stakeholders", [])
        
        return {
            "total_stakeholders": len(stakeholders),
            "active_participants": len([s for s in stakeholders if s.get("active", False)]),
            "pending_actions": len([s for s in stakeholders if s.get("pending_action", False)]),
            "engagement_score": self._calculate_engagement_score(stakeholders),
            "escalation_needed": any(s.get("escalation_required", False) for s in stakeholders)
        }
    
    def _calculate_engagement_score(self, stakeholders: List[Dict[str, Any]]) -> float:
        """Calculate stakeholder engagement score (0-100)."""
        if not stakeholders:
            return 0.0
        
        total_score = 0
        for stakeholder in stakeholders:
            score = 0
            if stakeholder.get("active", False):
                score += 40
            if stakeholder.get("responded", False):
                score += 30
            if stakeholder.get("provided_feedback", False):
                score += 30
            total_score += score
        
        return total_score / len(stakeholders)
    
    def _analyze_timeline(self, workflow_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze workflow timeline and provide scheduling insights."""
        start_time = workflow_data.get("start_time")
        deadline = workflow_data.get("deadline")
        current_time = datetime.now()
        
        timeline_analysis = {
            "status": "on_track",
            "time_remaining": None,
            "progress_percentage": 0,
            "bottlenecks": [],
            "schedule_recommendations": []
        }
        
        if start_time and deadline:
            try:
                start_dt = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
                deadline_dt = datetime.fromisoformat(deadline.replace('Z', '+00:00'))
                
                total_duration = (deadline_dt - start_dt).total_seconds()
                elapsed_time = (current_time - start_dt).total_seconds()
                remaining_time = (deadline_dt - current_time).total_seconds()
                
                timeline_analysis["time_remaining"] = remaining_time / 3600  # hours
                timeline_analysis["progress_percentage"] = (elapsed_time / total_duration) * 100
                
                if remaining_time < 0:
                    timeline_analysis["status"] = "overdue"
                elif remaining_time < total_duration * 0.2:
                    timeline_analysis["status"] = "urgent"
                elif elapsed_time > total_duration * 0.8:
                    timeline_analysis["status"] = "at_risk"
                
            except Exception as e:
                timeline_analysis["error"] = f"Timeline analysis failed: {str(e)}"
        
        return timeline_analysis
    
    def provide_decision_support(self, decision_context: Dict[str, Any]) -> Dict[str, Any]:
        """Provide AI-powered decision support for governance choices."""
        try:
            decision_type = decision_context.get("type", "general")
            options = decision_context.get("options", [])
            
            decision_support = {
                "timestamp": datetime.now().isoformat(),
                "recommended_option": None,
                "confidence_score": 0,
                "reasoning": [],
                "risk_analysis": {},
                "alternative_considerations": [],
                "follow_up_actions": []
            }
            
            # Analyze each option
            option_scores = []
            for option in options:
                score = self._score_decision_option(option, decision_context)
                option_scores.append((option, score))
            
            # Recommend best option
            if option_scores:
                best_option, best_score = max(option_scores, key=lambda x: x[1])
                decision_support["recommended_option"] = best_option
                decision_support["confidence_score"] = best_score
                decision_support["reasoning"] = self._generate_reasoning(best_option, decision_context)
            
            return decision_support
        except Exception as e:
            return {"error": f"Decision support failed: {str(e)}"}
    
    def _score_decision_option(self, option: Dict[str, Any], context: Dict[str, Any]) -> float:
        """Score a decision option based on various factors."""
        score = 50.0  # Base score
        
        # Risk factor scoring
        risk_level = option.get("risk_level", "medium")
        if risk_level == "low":
            score += 20
        elif risk_level == "medium":
            score += 10
        elif risk_level == "high":
            score -= 10
        elif risk_level == "critical":
            score -= 30
        
        # Compliance scoring
        if option.get("compliant", True):
            score += 15
        else:
            score -= 25
        
        # Cost-benefit scoring
        cost = option.get("cost", 5)  # 1-10 scale
        benefit = option.get("benefit", 5)  # 1-10 scale
        score += (benefit - cost) * 2
        
        # Timeline scoring
        implementation_time = option.get("implementation_time_hours", 24)
        if implementation_time <= 4:
            score += 10
        elif implementation_time <= 24:
            score += 5
        elif implementation_time <= 72:
            score -= 5
        else:
            score -= 15
        
        return max(0, min(100, score))
    
    def _generate_reasoning(self, option: Dict[str, Any], context: Dict[str, Any]) -> List[str]:
        """Generate reasoning for recommended decision."""
        reasoning = []
        
        if option.get("risk_level") == "low":
            reasoning.append("Low risk option with minimal negative impact")
        
        if option.get("compliant", True):
            reasoning.append("Fully compliant with governance policies")
        
        if option.get("benefit", 0) > option.get("cost", 0):
            reasoning.append("Positive cost-benefit ratio")
        
        if option.get("implementation_time_hours", 24) <= 24:
            reasoning.append("Can be implemented within reasonable timeframe")
        
        if option.get("stakeholder_support", 0) > 70:
            reasoning.append("Strong stakeholder support")
        
        return reasoning
    
    def generate_workflow_templates(self, workflow_type: str) -> Dict[str, Any]:
        """Generate contextual workflow templates based on type and history."""
        templates = {
            "bundle_approval": {
                "name": "Bundle Approval Workflow",
                "steps": [
                    "Initial submission and validation",
                    "Security scan and compliance check",
                    "Peer review and technical assessment",
                    "Stakeholder approval and sign-off",
                    "Final approval and deployment authorization"
                ],
                "required_roles": ["submitter", "reviewer", "security_officer", "approver"],
                "estimated_duration": "2-5 business days",
                "checkpoints": [
                    "Security scan completion",
                    "Minimum reviewer threshold met",
                    "All required signatures obtained"
                ]
            },
            "voting": {
                "name": "Governance Voting Workflow",
                "steps": [
                    "Proposal submission and formatting",
                    "Stakeholder notification and engagement",
                    "Voting period and quorum monitoring",
                    "Results compilation and verification",
                    "Decision implementation and communication"
                ],
                "required_roles": ["proposer", "voters", "vote_administrator", "implementer"],
                "estimated_duration": "1-2 weeks",
                "checkpoints": [
                    "Quorum achievement",
                    "Voting period completion",
                    "Results verification"
                ]
            },
            "compliance_review": {
                "name": "Compliance Review Workflow",
                "steps": [
                    "Compliance requirement identification",
                    "Current state assessment",
                    "Gap analysis and risk evaluation",
                    "Remediation plan development",
                    "Implementation and verification"
                ],
                "required_roles": ["compliance_officer", "subject_expert", "auditor", "implementer"],
                "estimated_duration": "1-3 weeks",
                "checkpoints": [
                    "Gap analysis completion",
                    "Remediation plan approval",
                    "Implementation verification"
                ]
            }
        }
        
        return templates.get(workflow_type, {"error": f"Unknown workflow type: {workflow_type}"})
    
    def get_contextual_help(self, query: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Provide contextual help and guidance for governance questions."""
        help_response = {
            "timestamp": datetime.now().isoformat(),
            "query": query,
            "suggestions": [],
            "related_workflows": [],
            "best_practices": [],
            "resources": []
        }
        
        # Analyze query for keywords
        query_lower = query.lower()
        
        if "approval" in query_lower:
            help_response["suggestions"].extend([
                "Check compliance requirements for approval workflows",
                "Verify all required signatures are obtained",
                "Review approval timeline and deadlines",
                "Ensure proper stakeholder notification"
            ])
            help_response["related_workflows"].append("bundle_approval")
        
        if "voting" in query_lower:
            help_response["suggestions"].extend([
                "Verify quorum requirements are met",
                "Check voting period compliance",
                "Review approval thresholds",
                "Ensure all eligible voters are notified"
            ])
            help_response["related_workflows"].append("voting")
        
        if "compliance" in query_lower:
            help_response["suggestions"].extend([
                "Review applicable compliance policies",
                "Check audit trail completeness",
                "Verify documentation requirements",
                "Assess risk mitigation measures"
            ])
            help_response["related_workflows"].append("compliance_review")
        
        # Add general best practices
        help_response["best_practices"] = [
            "Always document decision rationale",
            "Maintain clear audit trails",
            "Ensure stakeholder engagement",
            "Regular compliance monitoring",
            "Implement proper risk assessment"
        ]
        
        return help_response

# Singleton instance
governance_assistant = GovernanceAssistant()