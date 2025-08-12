#!/usr/bin/env python3
"""
Module Extractor for Abraham Integration
Extracts and adapts components from analyzed repositories for Abraham integration.
"""

import os
import shutil
import json
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
import re

@dataclass
class ExtractionResult:
    """Results of module extraction."""
    source_repo: str
    extracted_files: List[str]
    adapted_files: List[str]
    integration_points: List[str]
    compatibility_issues: List[str]
    success: bool

class ModuleExtractor:
    """Extracts and adapts modules from external repositories."""
    
    def __init__(self, workspace_dir: str = "./integrations/workspace", output_dir: str = "./integrations/modules"):
        self.workspace_dir = Path(workspace_dir)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Abraham's existing architecture patterns
        self.abraham_patterns = {
            "agent_base": "agents/base_agent.py",
            "orchestrator": "core/orchestrator.py",
            "config": "core/config.py",
            "logger": "core/logger.py",
            "api_blueprint": "api_endpoints.py"
        }
        
        # Extraction rules for different repo types
        self.extraction_rules = {
            "agentic-kernel": {
                "target_files": ["*.py", "requirements.txt"],
                "exclude_patterns": ["test_*", "example_*", "__pycache__"],
                "adaptation_type": "python_integration",
                "namespace": "agentic_kernel"
            },
            "collaborative-agents": {
                "target_files": ["*.py", "*.json"],
                "exclude_patterns": ["test_*", "demo_*"],
                "adaptation_type": "agent_extension",
                "namespace": "collaborative"
            },
            "lightning-admin": {
                "target_files": ["*.html", "*.css", "*.js", "*.scss"],
                "exclude_patterns": ["node_modules", "dist", "build"],
                "adaptation_type": "ui_integration",
                "namespace": "ui_components"
            },
            "safe-merge": {
                "target_files": [".github/workflows/*", "*.py", "*.sh"],
                "exclude_patterns": ["*.md"],
                "adaptation_type": "ci_integration", 
                "namespace": "ci_tools"
            },
            "triage-agent": {
                "target_files": ["*.py", "*.yaml", "*.yml"],
                "exclude_patterns": ["test_*", "examples"],
                "adaptation_type": "agent_extension",
                "namespace": "triage"
            }
        }
    
    def extract_files(self, repo_name: str, extraction_rules: Dict[str, Any]) -> List[Path]:
        """Extract files based on extraction rules."""
        repo_path = self.workspace_dir / repo_name
        extracted_files = []
        
        if not repo_path.exists():
            raise FileNotFoundError(f"Repository {repo_name} not found in workspace")
        
        target_patterns = extraction_rules.get("target_files", ["*"])
        exclude_patterns = extraction_rules.get("exclude_patterns", [])
        
        for pattern in target_patterns:
            for file_path in repo_path.rglob(pattern):
                if file_path.is_file():
                    # Check if file should be excluded
                    should_exclude = any(
                        exclude_pattern in str(file_path) 
                        for exclude_pattern in exclude_patterns
                    )
                    
                    if not should_exclude:
                        extracted_files.append(file_path)
        
        return extracted_files
    
    def adapt_python_module(self, file_path: Path, namespace: str, repo_name: str) -> str:
        """Adapt Python module for Abraham integration."""
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Add Abraham compatibility header
        header = f'''"""
Abraham Integration Module: {file_path.name}
Adapted from: {repo_name}
Namespace: {namespace}
Integration Date: {__import__('datetime').datetime.now().strftime('%Y-%m-%d')}
"""

# Abraham integration imports
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    from core.logger import ComplianceLogger
    from core.config import ConfigManager
    from agents.base_agent import BaseAgent
except ImportError:
    # Fallback imports for standalone testing
    pass

'''
        
        # Adapt common patterns
        adaptations = [
            # Update import statements
            (r'from (\w+) import', rf'from {namespace}.\1 import'),
            
            # Add Abraham compliance logging
            (r'print\((.*)\)', r'logger.info(\1) if "logger" in locals() else print(\1)'),
            
            # Standardize configuration access
            (r'config\[(["\'])([^"\']+)\1\]', r'config_manager.get_config().get("\2")'),
            
            # Add error handling
            (r'raise Exception\((.*)\)', r'raise Abraham{namespace.title()}Error(\1)'),
        ]
        
        adapted_content = content
        for pattern, replacement in adaptations:
            adapted_content = re.sub(pattern, replacement, adapted_content)
        
        return header + adapted_content
    
    def adapt_ui_component(self, file_path: Path, namespace: str, repo_name: str) -> str:
        """Adapt UI component for Abraham integration."""
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        if file_path.suffix.lower() in ['.html']:
            # Add Abraham theme integration
            header = f'''<!-- Abraham UI Component: {file_path.name} -->
<!-- Adapted from: {repo_name} -->
<!-- Integration Date: {__import__('datetime').datetime.now().strftime('%Y-%m-%d')} -->

<link rel="stylesheet" href="/static/css/output.css">
'''
            
            # Adapt CSS classes to Abraham theme
            adaptations = [
                (r'class="([^"]*)"', lambda m: f'class="{m.group(1)} abraham-{namespace}"'),
                (r'background-color:\s*#[0-9a-fA-F]{6}', 'background-color: var(--bg-primary)'),
                (r'color:\s*#[0-9a-fA-F]{6}', 'color: var(--text-primary)'),
            ]
            
            adapted_content = content
            for pattern, replacement in adaptations:
                if callable(replacement):
                    adapted_content = re.sub(pattern, replacement, adapted_content)
                else:
                    adapted_content = re.sub(pattern, replacement, adapted_content)
            
            return header + adapted_content
        
        elif file_path.suffix.lower() in ['.css', '.scss']:
            # Adapt CSS for Abraham theme
            header = f'''/* Abraham CSS Component: {file_path.name} */
/* Adapted from: {repo_name} */
/* Integration Date: {__import__('datetime').datetime.now().strftime('%Y-%m-%d')} */

@import '/static/css/output.css';

.{namespace}-component {{
  /* Component-specific styles */
}}

'''
            return header + content
        
        return content
    
    def adapt_ci_workflow(self, file_path: Path, namespace: str, repo_name: str) -> str:
        """Adapt CI/CD workflow for Abraham integration."""
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Add Abraham-specific workflow adaptations
        header = f'''# Abraham CI/CD Workflow: {file_path.name}
# Adapted from: {repo_name}
# Integration Date: {__import__('datetime').datetime.now().strftime('%Y-%m-%d')}

'''
        
        # Adapt workflow for Abraham structure
        adaptations = [
            (r'name: (.+)', rf'name: Abraham \1'),
            (r'python-version: (.+)', r'python-version: 3.11'),
            (r'node-version: (.+)', r'node-version: 20'),
        ]
        
        adapted_content = content
        for pattern, replacement in adaptations:
            adapted_content = re.sub(pattern, replacement, adapted_content)
        
        return header + adapted_content
    
    def create_integration_wrapper(self, repo_name: str, namespace: str, extracted_files: List[str]) -> str:
        """Create integration wrapper for extracted modules."""
        wrapper_content = f'''"""
Abraham Integration Wrapper: {repo_name}
Namespace: {namespace}
Generated: {__import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

This module provides a unified interface for {repo_name} components
integrated into Abraham's autonomous orchestration system.
"""

import logging
from typing import Dict, Any, Optional, List
from pathlib import Path

class {namespace.title()}Integration:
    """Integration wrapper for {repo_name} components."""
    
    def __init__(self, config_manager=None, logger=None):
        self.config_manager = config_manager
        self.logger = logger or logging.getLogger(f"abraham.{namespace}")
        self.components = {{}}
        self._initialize_components()
    
    def _initialize_components(self):
        """Initialize integrated components."""
        self.logger.info(f"Initializing {namespace} integration components")
        
        # Load configuration specific to this integration
        config = self.config_manager.get_config() if self.config_manager else {{}}
        integration_config = config.get(f"{namespace}_integration", {{}})
        
        # Initialize components based on integration type
        self._setup_component_registry(integration_config)
    
    def _setup_component_registry(self, config: Dict[str, Any]):
        """Set up component registry for this integration."""
        # Component registry will be populated based on extracted files
        pass
    
    def get_component(self, component_name: str) -> Optional[Any]:
        """Get a specific component by name."""
        return self.components.get(component_name)
    
    def list_components(self) -> List[str]:
        """List all available components."""
        return list(self.components.keys())
    
    def health_check(self) -> Dict[str, Any]:
        """Perform health check on integration components."""
        return {{
            "integration": "{namespace}",
            "status": "healthy",
            "components": len(self.components),
            "timestamp": __import__('datetime').datetime.now().isoformat()
        }}

# Export main integration class
__all__ = ['{namespace.title()}Integration']
'''
        
        return wrapper_content
    
    def extract_repository(self, repo_name: str) -> ExtractionResult:
        """Extract and adapt a complete repository."""
        print(f"\n=== Extracting {repo_name} ===")
        
        if repo_name not in self.extraction_rules:
            raise ValueError(f"No extraction rules defined for {repo_name}")
        
        extraction_rules = self.extraction_rules[repo_name]
        namespace = extraction_rules["namespace"]
        adaptation_type = extraction_rules["adaptation_type"]
        
        # Create output directory for this integration
        integration_dir = self.output_dir / namespace
        integration_dir.mkdir(exist_ok=True)
        
        try:
            # Extract files
            extracted_files = self.extract_files(repo_name, extraction_rules)
            print(f"📁 Extracted {len(extracted_files)} files")
            
            adapted_files = []
            compatibility_issues = []
            integration_points = []
            
            # Process each extracted file
            for file_path in extracted_files:
                try:
                    relative_path = file_path.relative_to(self.workspace_dir / repo_name)
                    output_path = integration_dir / relative_path
                    output_path.parent.mkdir(parents=True, exist_ok=True)
                    
                    # Adapt file content based on type
                    if adaptation_type == "python_integration" and file_path.suffix == '.py':
                        adapted_content = self.adapt_python_module(file_path, namespace, repo_name)
                        integration_points.append(f"Python module: {relative_path}")
                    elif adaptation_type == "ui_integration" and file_path.suffix in ['.html', '.css', '.js']:
                        adapted_content = self.adapt_ui_component(file_path, namespace, repo_name)
                        integration_points.append(f"UI component: {relative_path}")
                    elif adaptation_type == "ci_integration":
                        adapted_content = self.adapt_ci_workflow(file_path, namespace, repo_name)
                        integration_points.append(f"CI workflow: {relative_path}")
                    else:
                        # Copy file as-is for other types
                        with open(file_path, 'r', encoding='utf-8') as f:
                            adapted_content = f.read()
                    
                    # Write adapted content
                    with open(output_path, 'w', encoding='utf-8') as f:
                        f.write(adapted_content)
                    
                    adapted_files.append(str(relative_path))
                    
                except Exception as e:
                    compatibility_issues.append(f"Failed to adapt {relative_path}: {e}")
                    print(f"⚠️  Warning: {relative_path} - {e}")
            
            # Create integration wrapper
            wrapper_content = self.create_integration_wrapper(repo_name, namespace, adapted_files)
            wrapper_path = integration_dir / f"{namespace}_integration.py"
            with open(wrapper_path, 'w') as f:
                f.write(wrapper_content)
            
            adapted_files.append(f"{namespace}_integration.py")
            
            # Create __init__.py for package
            init_content = f'from .{namespace}_integration import {namespace.title()}Integration\n'
            with open(integration_dir / "__init__.py", 'w') as f:
                f.write(init_content)
            
            print(f"✅ Successfully adapted {len(adapted_files)} files")
            
            return ExtractionResult(
                source_repo=repo_name,
                extracted_files=[str(f) for f in extracted_files],
                adapted_files=adapted_files,
                integration_points=integration_points,
                compatibility_issues=compatibility_issues,
                success=True
            )
            
        except Exception as e:
            print(f"❌ Extraction failed: {e}")
            return ExtractionResult(
                source_repo=repo_name,
                extracted_files=[],
                adapted_files=[],
                integration_points=[],
                compatibility_issues=[str(e)],
                success=False
            )
    
    def extract_all_repositories(self) -> Dict[str, ExtractionResult]:
        """Extract all configured repositories."""
        results = {}
        
        print("Starting module extraction for Abraham integration...")
        
        for repo_name in self.extraction_rules:
            try:
                result = self.extract_repository(repo_name)
                results[repo_name] = result
                status = "✅" if result.success else "❌"
                print(f"{status} {repo_name}: {len(result.adapted_files)} files adapted")
            except Exception as e:
                print(f"❌ {repo_name}: Extraction failed - {e}")
        
        return results
    
    def generate_integration_manifest(self, results: Dict[str, ExtractionResult]) -> str:
        """Generate integration manifest for extracted modules."""
        manifest = f'''# Abraham Integration Manifest
Generated: {__import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## Extracted Modules

'''
        
        for repo_name, result in results.items():
            if result.success:
                namespace = self.extraction_rules[repo_name]["namespace"]
                manifest += f'''### {repo_name} → {namespace}
- **Adapted Files**: {len(result.adapted_files)}
- **Integration Points**: {len(result.integration_points)}
- **Status**: ✅ Success

**Key Integrations**:
'''
                for point in result.integration_points[:5]:  # Show first 5
                    manifest += f"  - {point}\n"
                
                if result.compatibility_issues:
                    manifest += f"\n**Compatibility Issues** ({len(result.compatibility_issues)}):\n"
                    for issue in result.compatibility_issues[:3]:  # Show first 3
                        manifest += f"  - {issue}\n"
            else:
                manifest += f'''### {repo_name}
- **Status**: ❌ Failed
- **Issues**: {len(result.compatibility_issues)}

'''
        
        manifest += '''
## Integration Usage

```python
# Import integrated modules
from integrations.modules.agentic_kernel import AgenticKernelIntegration
from integrations.modules.collaborative import CollaborativeIntegration

# Initialize integrations
config_manager = ConfigManager()
logger = ComplianceLogger()

agentic_integration = AgenticKernelIntegration(config_manager, logger)
collab_integration = CollaborativeIntegration(config_manager, logger)

# Use integrated components
orchestrator = agentic_integration.get_component('orchestrator')
collaboration_engine = collab_integration.get_component('group_chat')
```

## Next Steps

1. Review extracted modules for compatibility
2. Run integration tests
3. Update Abraham configuration
4. Deploy integrated components
'''
        
        return manifest

def main():
    """Main execution function."""
    extractor = ModuleExtractor()
    
    # Extract all repositories
    results = extractor.extract_all_repositories()
    
    # Generate manifest
    manifest = extractor.generate_integration_manifest(results)
    
    # Save manifest
    manifest_path = Path("integrations/integration_manifest.md")
    with open(manifest_path, 'w') as f:
        f.write(manifest)
    
    print(f"\n📋 Integration manifest saved to {manifest_path}")
    
    # Save results as JSON
    results_path = Path("integrations/extraction_results.json")
    with open(results_path, 'w') as f:
        json.dump({
            name: {
                "source_repo": result.source_repo,
                "success": result.success,
                "adapted_files_count": len(result.adapted_files),
                "integration_points_count": len(result.integration_points),
                "compatibility_issues_count": len(result.compatibility_issues),
                "adapted_files": result.adapted_files[:10],  # Limit for readability
                "integration_points": result.integration_points[:10],
                "compatibility_issues": result.compatibility_issues[:5]
            } for name, result in results.items()
        }, f, indent=2)
    
    print(f"📊 Extraction results saved to {results_path}")

if __name__ == "__main__":
    main()