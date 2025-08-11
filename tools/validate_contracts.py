#!/usr/bin/env python3
"""
Contract Validation Tool for Enterprise Orchestration System
CI-safe schema validator for module contracts and chain configurations
"""

import json
import sys
from pathlib import Path
from typing import Dict, List, Any, Optional
import jsonschema
from jsonschema import validate, ValidationError, Draft7Validator
import logging

logger = logging.getLogger(__name__)

class ContractValidator:
    """Validates module contracts and chain configurations against schemas."""
    
    def __init__(self, contracts_dir: str = "contracts"):
        self.contracts_dir = Path(contracts_dir)
        self.schemas = self._load_schemas()
    
    def _load_schemas(self) -> Dict[str, Dict[str, Any]]:
        """Load all schema files from contracts directory."""
        schemas = {}
        
        schema_files = [
            "module_contract.v1.json",
            "chain_config.v1.json", 
            "chain_config.schema.json",
            "mutation_block.v1.json"
        ]
        
        for schema_file in schema_files:
            schema_path = self.contracts_dir / schema_file
            if schema_path.exists():
                try:
                    with open(schema_path) as f:
                        schema = json.load(f)
                        schemas[schema_file] = schema
                        logger.info(f"Loaded schema: {schema_file}")
                except Exception as e:
                    logger.error(f"Failed to load schema {schema_file}: {e}")
            else:
                logger.warning(f"Schema file not found: {schema_path}")
        
        return schemas
    
    def validate_module_contract(self, contract_data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate a module contract against the schema."""
        result = {
            "valid": True,
            "errors": [],
            "warnings": []
        }
        
        schema = self.schemas.get("module_contract.v1.json")
        if not schema:
            result["valid"] = False
            result["errors"].append("Module contract schema not found")
            return result
        
        try:
            validate(contract_data, schema)
            
            # Additional business logic validations
            self._validate_module_contract_business_rules(contract_data, result)
            
        except ValidationError as e:
            result["valid"] = False
            result["errors"].append(f"Schema validation failed: {e.message}")
            if e.path:
                result["errors"].append(f"Path: {' -> '.join(map(str, e.path))}")
        
        return result
    
    def validate_chain_config(self, config_data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate chain configuration against the schema."""
        result = {
            "valid": True,
            "errors": [],
            "warnings": []
        }
        
        # Try both schema files
        schema = self.schemas.get("chain_config.schema.json") or self.schemas.get("chain_config.v1.json")
        if not schema:
            result["valid"] = False
            result["errors"].append("Chain config schema not found")
            return result
        
        try:
            validate(config_data, schema)
            
            # Additional validations
            self._validate_chain_config_business_rules(config_data, result)
            
        except ValidationError as e:
            result["valid"] = False
            result["errors"].append(f"Schema validation failed: {e.message}")
            if e.path:
                result["errors"].append(f"Path: {' -> '.join(map(str, e.path))}")
        
        return result
    
    def validate_mutation_block(self, mutation_data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate mutation block against the schema."""
        result = {
            "valid": True,
            "errors": [],
            "warnings": []
        }
        
        schema = self.schemas.get("mutation_block.v1.json")
        if not schema:
            result["valid"] = False
            result["errors"].append("Mutation block schema not found")
            return result
        
        try:
            validate(mutation_data, schema)
            
            # Additional validations
            self._validate_mutation_block_business_rules(mutation_data, result)
            
        except ValidationError as e:
            result["valid"] = False
            result["errors"].append(f"Schema validation failed: {e.message}")
            if e.path:
                result["errors"].append(f"Path: {' -> '.join(map(str, e.path))}")
        
        return result
    
    def _validate_module_contract_business_rules(self, contract: Dict[str, Any], result: Dict[str, Any]):
        """Apply business logic validations for module contracts."""
        
        # Check for dangerous side effects
        side_effects = contract.get("side_effects", [])
        if "exec" in side_effects and not contract.get("capabilities", []):
            result["warnings"].append("Module with 'exec' side effect should declare required capabilities")
        
        # Check timeout vs retries
        timeout_ms = contract.get("timeout_ms", 30000)
        max_retries = contract.get("max_retries", 3)
        if timeout_ms < 5000 and max_retries > 1:
            result["warnings"].append("Short timeout with multiple retries may cause issues")
        
        # Validate egress domains
        egress_domains = contract.get("egress_domains", [])
        for domain in egress_domains:
            if not domain or "localhost" in domain:
                result["warnings"].append(f"Suspicious egress domain: {domain}")
    
    def _validate_chain_config_business_rules(self, config: Dict[str, Any], result: Dict[str, Any]):
        """Apply business logic validations for chain configurations."""
        
        graph = config.get("graph", [])
        
        # Build node map for validation
        node_map = {node["id"]: node for node in graph}
        
        # Validate node references
        for node in graph:
            # Check next references
            next_nodes = node.get("next", [])
            if isinstance(next_nodes, list):
                for next_ref in next_nodes:
                    if isinstance(next_ref, str):
                        if next_ref not in node_map:
                            result["errors"].append(f"Node {node['id']} references unknown node: {next_ref}")
                    elif isinstance(next_ref, dict):
                        # Conditional edge
                        then_node = next_ref.get("then")
                        else_node = next_ref.get("else")
                        if then_node and then_node not in node_map:
                            result["errors"].append(f"Node {node['id']} conditional references unknown node: {then_node}")
                        if else_node and else_node not in node_map:
                            result["errors"].append(f"Node {node['id']} conditional references unknown node: {else_node}")
            
            # Check parallel references
            parallel_nodes = node.get("parallel", [])
            for parallel_ref in parallel_nodes:
                if parallel_ref not in node_map:
                    result["errors"].append(f"Node {node['id']} parallel references unknown node: {parallel_ref}")
        
        # Check for cycles (basic detection)
        if self._has_cycles(graph):
            result["errors"].append("Graph contains cycles - may cause infinite loops")
        
        # Check for unreachable nodes
        reachable = self._find_reachable_nodes(graph)
        all_nodes = set(node["id"] for node in graph)
        unreachable = all_nodes - reachable
        if unreachable:
            result["warnings"].append(f"Unreachable nodes detected: {list(unreachable)}")
    
    def _validate_mutation_block_business_rules(self, mutation: Dict[str, Any], result: Dict[str, Any]):
        """Apply business logic validations for mutation blocks."""
        
        # Check risk vs patch size
        risk = mutation.get("risk", "MEDIUM")
        patch = mutation.get("patch", [])
        
        if risk == "LOW" and len(patch) > 5:
            result["warnings"].append("LOW risk mutation with many changes - consider breaking into smaller mutations")
        
        if risk == "CRITICAL" and len(patch) == 1:
            result["warnings"].append("CRITICAL risk for single change - verify risk assessment")
        
        # Check for dangerous operations
        for op in patch:
            if op.get("op") == "remove" and "/policies" in op.get("path", ""):
                result["warnings"].append("Removing policy configuration - ensure approval is obtained")
    
    def _has_cycles(self, graph: List[Dict[str, Any]]) -> bool:
        """Basic cycle detection in graph."""
        node_map = {node["id"]: node for node in graph}
        visited = set()
        rec_stack = set()
        
        def visit(node_id):
            if node_id in rec_stack:
                return True
            if node_id in visited:
                return False
            
            visited.add(node_id)
            rec_stack.add(node_id)
            
            node = node_map.get(node_id)
            if not node:
                return False
            
            # Check next nodes
            next_nodes = node.get("next", [])
            for next_ref in next_nodes:
                if isinstance(next_ref, str):
                    if visit(next_ref):
                        return True
                elif isinstance(next_ref, dict):
                    if visit(next_ref.get("then", "")) or visit(next_ref.get("else", "")):
                        return True
            
            # Check parallel nodes
            parallel_nodes = node.get("parallel", [])
            for parallel_ref in parallel_nodes:
                if visit(parallel_ref):
                    return True
            
            rec_stack.remove(node_id)
            return False
        
        for node in graph:
            if node["id"] not in visited:
                if visit(node["id"]):
                    return True
        
        return False
    
    def _find_reachable_nodes(self, graph: List[Dict[str, Any]]) -> set:
        """Find all reachable nodes from entry points."""
        if not graph:
            return set()
        
        node_map = {node["id"]: node for node in graph}
        reachable = set()
        
        # Start from first node (assuming it's an entry point)
        start_node = graph[0]["id"]
        
        def visit(node_id):
            if node_id in reachable or node_id not in node_map:
                return
            
            reachable.add(node_id)
            node = node_map[node_id]
            
            # Visit next nodes
            next_nodes = node.get("next", [])
            for next_ref in next_nodes:
                if isinstance(next_ref, str):
                    visit(next_ref)
                elif isinstance(next_ref, dict):
                    visit(next_ref.get("then", ""))
                    visit(next_ref.get("else", ""))
            
            # Visit parallel nodes
            parallel_nodes = node.get("parallel", [])
            for parallel_ref in parallel_nodes:
                visit(parallel_ref)
        
        visit(start_node)
        return reachable

def validate_file(filepath: str, validator: ContractValidator) -> bool:
    """Validate a single file and print results."""
    path = Path(filepath)
    
    if not path.exists():
        print(f"❌ File not found: {filepath}")
        return False
    
    try:
        with open(path) as f:
            data = json.load(f)
    except Exception as e:
        print(f"❌ Failed to load {filepath}: {e}")
        return False
    
    # Determine validation type based on filename/content
    if "chain_config" in path.name:
        result = validator.validate_chain_config(data)
        config_type = "Chain Config"
    elif "mutation" in path.name:
        result = validator.validate_mutation_block(data)
        config_type = "Mutation Block"
    else:
        result = validator.validate_module_contract(data)
        config_type = "Module Contract"
    
    print(f"\n📋 Validating {config_type}: {path.name}")
    print("=" * 50)
    
    if result["valid"]:
        print("✅ Validation passed")
    else:
        print("❌ Validation failed")
        for error in result["errors"]:
            print(f"  Error: {error}")
    
    if result["warnings"]:
        print("⚠️  Warnings:")
        for warning in result["warnings"]:
            print(f"  Warning: {warning}")
    
    return result["valid"]

def main():
    """Command-line interface for contract validation."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Validate contracts and configurations")
    parser.add_argument("files", nargs="*", help="Files to validate")
    parser.add_argument("--contracts-dir", default="contracts", help="Contracts directory")
    parser.add_argument("--chain-config", help="Validate specific chain config file")
    parser.add_argument("--all", action="store_true", help="Validate all common config files")
    
    args = parser.parse_args()
    
    validator = ContractValidator(args.contracts_dir)
    
    files_to_validate = []
    
    if args.all:
        # Add common files
        common_files = [
            "chain_config.json",
            "registry.json",
            "spec_mutations/latest_mutation.json"
        ]
        files_to_validate.extend([f for f in common_files if Path(f).exists()])
    
    if args.chain_config:
        files_to_validate.append(args.chain_config)
    
    files_to_validate.extend(args.files)
    
    if not files_to_validate:
        print("No files specified for validation")
        print("Use --all to validate common files, or specify files explicitly")
        return 1
    
    print("🔍 Enterprise Contract Validator")
    print("=" * 50)
    
    all_valid = True
    
    for filepath in files_to_validate:
        if not validate_file(filepath, validator):
            all_valid = False
    
    if all_valid:
        print(f"\n✅ All {len(files_to_validate)} files passed validation")
        return 0
    else:
        print(f"\n❌ Some files failed validation")
        return 1

if __name__ == "__main__":
    exit(main())