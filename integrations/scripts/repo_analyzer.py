#!/usr/bin/env python3
"""
Repository Analyzer for Abraham Integration
Analyzes target repositories and extracts compatible modules for integration.
"""

import os
import json
import subprocess
from pathlib import Path
from typing import Dict, List, Any
from dataclasses import dataclass
from datetime import datetime

@dataclass
class RepoAnalysis:
    """Repository analysis results."""
    repo_url: str
    repo_name: str
    primary_language: str
    key_files: List[str]
    dependencies: List[str]
    integration_points: List[str]
    compatibility_score: float
    extraction_plan: Dict[str, Any]

class RepositoryAnalyzer:
    """Analyzes external repositories for Abraham integration."""
    
    def __init__(self, workspace_dir: str = "./integrations/workspace"):
        self.workspace_dir = Path(workspace_dir)
        self.workspace_dir.mkdir(parents=True, exist_ok=True)
        
        self.target_repos = {
            "agentic-kernel": {
                "url": "https://github.com/Qredence/Agentic-Kernel",
                "priority": "high",
                "target_module": "core/orchestrator.py",
                "key_features": ["A2A communication", "dynamic planning", "plugin architecture"]
            },
            "collaborative-agents": {
                "url": "https://github.com/pawel87/semantic-kernel-collaborative-agents",
                "priority": "high", 
                "target_module": "agents/collaborative_agent.py",
                "key_features": ["round-robin orchestration", "typed outputs", "group chat"]
            },
            "lightning-admin": {
                "url": "https://github.com/azouaoui-med/lightning-admin-angular",
                "priority": "medium",
                "target_module": "templates/mobile_dashboard.html",
                "key_features": ["responsive design", "mobile gestures", "dark mode"]
            },
            "safe-merge": {
                "url": "https://github.com/ireddick/safe-main-merge-ci-test",
                "priority": "high",
                "target_module": "ci/safe_merge.py", 
                "key_features": ["merge validation", "GitHub Actions", "pre-push testing"]
            },
            "triage-agent": {
                "url": "https://github.com/adept-at/adept-triage-agent",
                "priority": "medium",
                "target_module": "agents/triage_agent.py",
                "key_features": ["multimodal analysis", "confidence scoring", "Slack integration"]
            }
        }
    
    def clone_repository(self, repo_name: str, repo_url: str) -> bool:
        """Clone repository to workspace."""
        repo_path = self.workspace_dir / repo_name
        
        if repo_path.exists():
            print(f"Repository {repo_name} already exists, pulling latest changes...")
            try:
                subprocess.run(["git", "pull"], cwd=repo_path, check=True, capture_output=True)
                return True
            except subprocess.CalledProcessError as e:
                print(f"Failed to pull {repo_name}: {e}")
                return False
        
        try:
            subprocess.run(["git", "clone", repo_url, str(repo_path)], check=True, capture_output=True)
            print(f"Successfully cloned {repo_name}")
            return True
        except subprocess.CalledProcessError as e:
            print(f"Failed to clone {repo_name}: {e}")
            return False
    
    def analyze_structure(self, repo_path: Path) -> Dict[str, Any]:
        """Analyze repository structure and identify key components."""
        analysis = {
            "languages": {},
            "frameworks": [],
            "key_files": [],
            "dependencies": [],
            "structure": {}
        }
        
        # Count file types
        for file_path in repo_path.rglob("*"):
            if file_path.is_file() and not any(ignore in str(file_path) for ignore in ['.git', 'node_modules', '__pycache__']):
                suffix = file_path.suffix.lower()
                analysis["languages"][suffix] = analysis["languages"].get(suffix, 0) + 1
                
                # Identify key files
                if file_path.name in ['requirements.txt', 'package.json', 'setup.py', 'pyproject.toml', 'Dockerfile', 'README.md']:
                    analysis["key_files"].append(str(file_path.relative_to(repo_path)))
        
        # Identify primary language
        if analysis["languages"]:
            primary_lang = max(analysis["languages"], key=analysis["languages"].get)
            analysis["primary_language"] = primary_lang
        
        return analysis
    
    def extract_dependencies(self, repo_path: Path) -> List[str]:
        """Extract project dependencies."""
        dependencies = []
        
        # Python dependencies
        req_files = ["requirements.txt", "pyproject.toml", "setup.py"]
        for req_file in req_files:
            req_path = repo_path / req_file
            if req_path.exists():
                try:
                    with open(req_path, 'r') as f:
                        content = f.read()
                        if req_file == "requirements.txt":
                            dependencies.extend([line.strip() for line in content.split('\n') if line.strip() and not line.startswith('#')])
                        elif req_file == "package.json":
                            pkg_data = json.loads(content)
                            if "dependencies" in pkg_data:
                                dependencies.extend(pkg_data["dependencies"].keys())
                except Exception as e:
                    print(f"Error reading {req_file}: {e}")
        
        return dependencies
    
    def calculate_compatibility(self, repo_analysis: Dict[str, Any], repo_config: Dict[str, Any]) -> float:
        """Calculate compatibility score with Abraham architecture."""
        score = 0.0
        
        # Language compatibility
        primary_lang = repo_analysis.get("primary_language", "")
        if primary_lang in [".py", ".js", ".html", ".css"]:
            score += 0.3
        
        # Framework compatibility  
        dependencies = repo_analysis.get("dependencies", [])
        compatible_deps = ["flask", "react", "fastapi", "nodejs", "python"]
        if any(dep in str(dependencies).lower() for dep in compatible_deps):
            score += 0.2
        
        # Priority weighting
        priority = repo_config.get("priority", "medium")
        if priority == "high":
            score += 0.3
        elif priority == "medium":
            score += 0.2
        
        # Structure compatibility
        if "README.md" in repo_analysis.get("key_files", []):
            score += 0.1
        
        return min(score, 1.0)
    
    def generate_extraction_plan(self, repo_name: str, repo_analysis: Dict[str, Any], repo_config: Dict[str, Any]) -> Dict[str, Any]:
        """Generate plan for extracting and integrating repository components."""
        plan = {
            "extraction_method": "selective_copy",
            "target_files": [],
            "integration_steps": [],
            "compatibility_layers": [],
            "testing_strategy": []
        }
        
        # Determine extraction method based on language
        primary_lang = repo_analysis.get("primary_language", "")
        if primary_lang == ".py":
            plan["extraction_method"] = "python_module_adaptation"
            plan["integration_steps"].append("Create Python compatibility wrapper")
        elif primary_lang in [".js", ".html", ".css"]:
            plan["extraction_method"] = "frontend_component_integration"
            plan["integration_steps"].append("Adapt UI components for Abraham interface")
        
        # Add specific integration steps based on features
        features = repo_config.get("key_features", [])
        for feature in features:
            if "A2A communication" in feature:
                plan["integration_steps"].append("Implement A2A message handler")
            elif "responsive design" in feature:
                plan["integration_steps"].append("Integrate responsive CSS components")
            elif "GitHub Actions" in feature:
                plan["integration_steps"].append("Adapt CI/CD workflows")
        
        return plan
    
    def analyze_repository(self, repo_name: str) -> RepoAnalysis:
        """Perform complete analysis of a target repository."""
        repo_config = self.target_repos[repo_name]
        repo_url = repo_config["url"]
        
        print(f"\n=== Analyzing {repo_name} ===")
        
        # Clone repository
        if not self.clone_repository(repo_name, repo_url):
            raise Exception(f"Failed to clone {repo_name}")
        
        repo_path = self.workspace_dir / repo_name
        
        # Analyze structure
        structure_analysis = self.analyze_structure(repo_path)
        dependencies = self.extract_dependencies(repo_path)
        
        # Calculate compatibility
        compatibility_score = self.calculate_compatibility(structure_analysis, repo_config)
        
        # Generate extraction plan
        extraction_plan = self.generate_extraction_plan(repo_name, structure_analysis, repo_config)
        
        return RepoAnalysis(
            repo_url=repo_url,
            repo_name=repo_name,
            primary_language=structure_analysis.get("primary_language", "unknown"),
            key_files=structure_analysis.get("key_files", []),
            dependencies=dependencies,
            integration_points=repo_config.get("key_features", []),
            compatibility_score=compatibility_score,
            extraction_plan=extraction_plan
        )
    
    def analyze_all_repositories(self) -> Dict[str, RepoAnalysis]:
        """Analyze all target repositories."""
        results = {}
        
        print("Starting repository analysis for Abraham integration...")
        
        for repo_name in self.target_repos:
            try:
                analysis = self.analyze_repository(repo_name)
                results[repo_name] = analysis
                print(f"✅ {repo_name}: Compatibility {analysis.compatibility_score:.1%}")
            except Exception as e:
                print(f"❌ {repo_name}: Analysis failed - {e}")
        
        return results
    
    def generate_integration_report(self, analyses: Dict[str, RepoAnalysis]) -> str:
        """Generate comprehensive integration report."""
        report = f"""
# Abraham Repository Integration Analysis
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## Executive Summary

Analyzed {len(analyses)} target repositories for integration with Abraham's autonomous orchestration system.

### Compatibility Scores
"""
        
        for repo_name, analysis in sorted(analyses.items(), key=lambda x: x[1].compatibility_score, reverse=True):
            status = "🟢 High" if analysis.compatibility_score > 0.7 else "🟡 Medium" if analysis.compatibility_score > 0.4 else "🔴 Low"
            report += f"- **{repo_name}**: {analysis.compatibility_score:.1%} {status}\n"
        
        report += "\n## Detailed Analysis\n"
        
        for repo_name, analysis in analyses.items():
            report += f"""
### {repo_name}
- **Primary Language**: {analysis.primary_language}
- **Key Files**: {', '.join(analysis.key_files[:5])}
- **Dependencies**: {len(analysis.dependencies)} packages
- **Integration Method**: {analysis.extraction_plan.get('extraction_method', 'TBD')}
- **Target Module**: {self.target_repos[repo_name]['target_module']}

**Extraction Plan**:
"""
            for step in analysis.extraction_plan.get('integration_steps', []):
                report += f"  - {step}\n"
        
        report += """
## Recommended Integration Order

1. **High Priority** (Compatibility > 70%):
   - Implement core orchestration enhancements
   - Integrate collaborative agent framework
   
2. **Medium Priority** (Compatibility 40-70%):
   - Adapt UI components and responsive design
   - Integrate error triage capabilities
   
3. **Future Consideration** (Compatibility < 40%):
   - Evaluate alternative implementations
   - Consider custom development

## Next Steps

1. Review analysis results with development team
2. Create integration branches for high-priority repositories
3. Begin selective component extraction
4. Implement compatibility layers and testing
"""
        
        return report

def main():
    """Main execution function."""
    analyzer = RepositoryAnalyzer()
    
    # Analyze all repositories
    analyses = analyzer.analyze_all_repositories()
    
    # Generate report
    report = analyzer.generate_integration_report(analyses)
    
    # Save report
    report_path = Path("integrations/analysis_report.md")
    with open(report_path, 'w') as f:
        f.write(report)
    
    print(f"\n📊 Analysis complete! Report saved to {report_path}")
    
    # Save detailed results as JSON
    results_path = Path("integrations/analysis_results.json")
    with open(results_path, 'w') as f:
        json.dump({
            name: {
                "repo_url": analysis.repo_url,
                "primary_language": analysis.primary_language,
                "compatibility_score": analysis.compatibility_score,
                "key_files": analysis.key_files,
                "dependencies": analysis.dependencies[:10],  # Limit for readability
                "extraction_plan": analysis.extraction_plan
            } for name, analysis in analyses.items()
        }, f, indent=2)
    
    print(f"📋 Detailed results saved to {results_path}")

if __name__ == "__main__":
    main()