"""
Validation Gates API for Autonomous Evolution
Provides compliance, fabric, and risk validation gates
"""

from flask import Blueprint, request, jsonify
import os
import json
import hashlib
from pathlib import Path
from datetime import datetime

gates_bp = Blueprint('gates', __name__, url_prefix='/api/gates')

@gates_bp.route('/fabric_validate', methods=['POST'])
def fabric_validate():
    """Validate system against fabric compliance requirements"""
    try:
        # Configuration from environment
        schema_path = os.environ.get("FABRIC_SCHEMA_FILE")
        bundle_path = os.environ.get("FABRIC_BUNDLE_FILE")
        
        if not (schema_path and bundle_path):
            # Default validation for orchestration system
            return jsonify({
                "ok": True,
                "detail": "Default validation - schema/bundle not configured",
                "validation_type": "orchestration_default",
                "timestamp": datetime.utcnow().isoformat() + 'Z'
            })
        
        try:
            schema = json.loads(Path(schema_path).read_text())
            bundle = json.loads(Path(bundle_path).read_text())
        except Exception as e:
            return jsonify({
                "ok": False,
                "error": f"File loading failed: {str(e)}",
                "timestamp": datetime.utcnow().isoformat() + 'Z'
            }), 400
        
        # Comprehensive validation
        validation_results = {
            "structure_valid": False,
            "schema_compliance": False,
            "required_fields": [],
            "missing_fields": [],
            "validation_score": 0.0
        }
        
        if isinstance(schema, dict) and isinstance(bundle, dict):
            validation_results["structure_valid"] = True
            
            # Check required schema fields
            required_fields = list(schema.keys())
            missing_fields = [field for field in required_fields if field not in bundle]
            
            validation_results["required_fields"] = required_fields
            validation_results["missing_fields"] = missing_fields
            validation_results["schema_compliance"] = len(missing_fields) == 0
            
            # Calculate validation score
            if required_fields:
                validation_results["validation_score"] = (len(required_fields) - len(missing_fields)) / len(required_fields)
            else:
                validation_results["validation_score"] = 1.0
        
        validation_passed = (
            validation_results["structure_valid"] and 
            validation_results["schema_compliance"] and 
            validation_results["validation_score"] >= 0.8
        )
        
        return jsonify({
            "ok": validation_passed,
            "validation": validation_results,
            "timestamp": datetime.utcnow().isoformat() + 'Z'
        })
        
    except Exception as e:
        return jsonify({
            "ok": False,
            "error": f"Fabric validation failed: {str(e)}",
            "timestamp": datetime.utcnow().isoformat() + 'Z'
        }), 500

@gates_bp.route('/merge_score', methods=['GET'])
def get_merge_score():
    """Calculate risk score for proposed changes"""
    try:
        # Environment override for testing
        env_risk = os.environ.get("MERGE_RISK")
        if env_risk:
            risk_score = float(env_risk)
            return jsonify({
                "risk": risk_score,
                "source": "environment_override",
                "timestamp": datetime.utcnow().isoformat() + 'Z'
            })
        
        # Calculate risk based on system state
        risk_factors = {
            "system_complexity": 0.1,
            "recent_changes": 0.1,
            "governance_status": 0.0,
            "evolution_readiness": 0.1
        }
        
        # Check governance system health
        try:
            import requests
            response = requests.get("http://localhost:5000/api/governance/status", timeout=10)
            if response.status_code == 200:
                gov_data = response.json()
                bundle_count = gov_data.get("bundles", {}).get("total", 0)
                pending_votes = gov_data.get("votes", {}).get("pending", 0)
                
                # Lower risk if governance is stable
                if bundle_count > 0 and pending_votes == 0:
                    risk_factors["governance_status"] = 0.0
                elif pending_votes > 3:
                    risk_factors["governance_status"] = 0.3
                else:
                    risk_factors["governance_status"] = 0.1
            else:
                risk_factors["governance_status"] = 0.2
        except:
            risk_factors["governance_status"] = 0.2
        
        # Check evolution system readiness
        try:
            response = requests.get("http://localhost:5000/api/evolution/status", timeout=10)
            if response.status_code == 200:
                evo_data = response.json()
                gap_count = evo_data.get("statistics", {}).get("identified_gaps", 0)
                
                # Higher risk if many gaps identified
                if gap_count > 5:
                    risk_factors["evolution_readiness"] = 0.4
                elif gap_count > 2:
                    risk_factors["evolution_readiness"] = 0.2
                else:
                    risk_factors["evolution_readiness"] = 0.1
            else:
                risk_factors["evolution_readiness"] = 0.3
        except:
            risk_factors["evolution_readiness"] = 0.3
        
        # Calculate total risk score
        total_risk = sum(risk_factors.values())
        total_risk = min(1.0, max(0.0, total_risk))  # Clamp to [0, 1]
        
        return jsonify({
            "risk": total_risk,
            "factors": risk_factors,
            "risk_level": "low" if total_risk < 0.3 else "medium" if total_risk < 0.7 else "high",
            "source": "calculated",
            "timestamp": datetime.utcnow().isoformat() + 'Z'
        })
        
    except Exception as e:
        return jsonify({
            "risk": 0.5,
            "error": f"Risk calculation failed: {str(e)}",
            "source": "fallback",
            "timestamp": datetime.utcnow().isoformat() + 'Z'
        })

@gates_bp.route('/compliance_check', methods=['POST'])
def compliance_check():
    """Comprehensive compliance validation"""
    try:
        data = request.get_json() or {}
        check_type = data.get("type", "full")
        
        compliance_results = {
            "audit_compliance": False,
            "governance_compliance": False,
            "evolution_compliance": False,
            "overall_score": 0.0,
            "recommendations": []
        }
        
        # Check audit system compliance
        try:
            response = requests.get("http://localhost:5000/api/audit/statistics", timeout=10)
            if response.status_code == 200:
                audit_data = response.json()
                compliance_results["audit_compliance"] = audit_data.get("total_entries", 0) > 0
            else:
                compliance_results["recommendations"].append("Audit system needs activation")
        except:
            compliance_results["recommendations"].append("Audit system unreachable")
        
        # Check governance compliance
        try:
            response = requests.get("http://localhost:5000/api/governance/status", timeout=10)
            if response.status_code == 200:
                gov_data = response.json()
                bundles = gov_data.get("bundles", {}).get("total", 0)
                compliance_results["governance_compliance"] = bundles > 0
                if bundles == 0:
                    compliance_results["recommendations"].append("Initialize governance bundles")
            else:
                compliance_results["recommendations"].append("Governance system needs configuration")
        except:
            compliance_results["recommendations"].append("Governance system unreachable")
        
        # Check evolution system compliance
        try:
            response = requests.get("http://localhost:5000/api/evolution/health", timeout=10)
            if response.status_code == 200:
                evo_data = response.json()
                compliance_results["evolution_compliance"] = evo_data.get("status") == "healthy"
            else:
                compliance_results["recommendations"].append("Evolution system needs health check")
        except:
            compliance_results["recommendations"].append("Evolution system unreachable")
        
        # Calculate overall compliance score
        compliance_checks = [
            compliance_results["audit_compliance"],
            compliance_results["governance_compliance"],
            compliance_results["evolution_compliance"]
        ]
        compliance_results["overall_score"] = sum(compliance_checks) / len(compliance_checks)
        
        return jsonify({
            "compliance": compliance_results,
            "passed": compliance_results["overall_score"] >= 0.8,
            "timestamp": datetime.utcnow().isoformat() + 'Z'
        })
        
    except Exception as e:
        return jsonify({
            "compliance": {"overall_score": 0.0, "error": str(e)},
            "passed": False,
            "timestamp": datetime.utcnow().isoformat() + 'Z'
        }), 500

@gates_bp.route('/security_scan', methods=['POST'])
def security_scan():
    """Security validation for system changes"""
    try:
        data = request.get_json() or {}
        scan_type = data.get("scan_type", "basic")
        
        security_results = {
            "configuration_security": True,
            "api_security": True,
            "data_integrity": True,
            "access_control": True,
            "security_score": 1.0,
            "vulnerabilities": [],
            "recommendations": []
        }
        
        # Check for common security issues
        vulnerabilities = []
        
        # Check if sandbox mode is properly configured
        sandbox_mode = os.environ.get("CUA_SANDBOX", "1")
        if sandbox_mode == "0":
            vulnerabilities.append({
                "type": "configuration",
                "severity": "medium",
                "description": "Sandbox mode is disabled - changes will be applied directly"
            })
        
        # Check for exposed secrets in environment
        sensitive_vars = ["API_KEY", "SECRET", "PASSWORD", "TOKEN"]
        for var in os.environ:
            if any(sensitive in var.upper() for sensitive in sensitive_vars):
                if len(os.environ[var]) < 20:  # Likely a test/weak secret
                    vulnerabilities.append({
                        "type": "secrets",
                        "severity": "low", 
                        "description": f"Potentially weak secret in {var}"
                    })
        
        # Update security results
        security_results["vulnerabilities"] = vulnerabilities
        if vulnerabilities:
            high_severity = len([v for v in vulnerabilities if v["severity"] == "high"])
            medium_severity = len([v for v in vulnerabilities if v["severity"] == "medium"])
            
            # Reduce score based on vulnerabilities
            score_reduction = (high_severity * 0.3) + (medium_severity * 0.1)
            security_results["security_score"] = max(0.0, 1.0 - score_reduction)
        
        # Generate recommendations
        if security_results["security_score"] < 0.8:
            security_results["recommendations"].append("Address identified vulnerabilities before deployment")
        if sandbox_mode == "0":
            security_results["recommendations"].append("Enable sandbox mode for safer testing")
        
        return jsonify({
            "security": security_results,
            "passed": security_results["security_score"] >= 0.7,
            "timestamp": datetime.utcnow().isoformat() + 'Z'
        })
        
    except Exception as e:
        return jsonify({
            "security": {"security_score": 0.0, "error": str(e)},
            "passed": False,
            "timestamp": datetime.utcnow().isoformat() + 'Z'
        }), 500

@gates_bp.route('/health', methods=['GET'])
def gates_health():
    """Health check for validation gates system"""
    try:
        return jsonify({
            "status": "healthy",
            "gates_available": ["fabric_validate", "merge_score", "compliance_check", "security_scan"],
            "timestamp": datetime.utcnow().isoformat() + 'Z'
        })
    except Exception as e:
        return jsonify({
            "status": "unhealthy",
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat() + 'Z'
        }), 500