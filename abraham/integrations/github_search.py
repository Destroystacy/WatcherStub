#!/usr/bin/env python3
"""
GitHub Repository Search and Integration System
Implements intelligent repository discovery and absorption for Abraham
"""

import os
import json
import asyncio
import aiohttp
from typing import Dict, List, Any, Optional, AsyncGenerator
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
import logging

@dataclass
class SearchCriteria:
    """Repository search criteria configuration."""
    keywords: List[str]
    language: Optional[str] = None
    min_stars: int = 10
    max_age_days: int = 365
    license_types: List[str] = None
    exclude_forks: bool = True
    include_archived: bool = False

@dataclass
class RepoMatch:
    """Repository match result."""
    full_name: str
    description: str
    language: str
    stars: int
    forks: int
    last_updated: str
    license: Optional[str]
    topics: List[str]
    size_kb: int
    relevance_score: float
    integration_potential: str
    clone_url: str

class GitHubSearchEngine:
    """Advanced GitHub repository search with intelligent filtering."""
    
    def __init__(self, token: Optional[str] = None):
        self.token = token or os.getenv('GITHUB_TOKEN')
        self.api_base = "https://api.github.com"
        self.session: Optional[aiohttp.ClientSession] = None
        
        # Search configurations from the provided brief
        self.search_configs = {
            "agentic_kernels": SearchCriteria(
                keywords=["agentic", "kernel", "A2A", "orchestration", "nested", "planning", 
                         "capability", "discovery", "collaborative", "memory", "multi-agent"],
                language="Python",
                min_stars=5,
                license_types=["MIT", "Apache-2.0", "BSD-3-Clause"]
            ),
            "langgraph_workflows": SearchCriteria(
                keywords=["LangGraph", "conditional", "routing", "vector", "search", "RAG", 
                         "multi-agent", "workflow", "enterprise", "documents"],
                language="Python",
                min_stars=3,
                license_types=["MIT", "Apache-2.0"]
            ),
            "mobile_dashboards": SearchCriteria(
                keywords=["react", "tailwind", "admin", "dashboard", "mobile", "responsive",
                         "dark", "mode", "theme", "tokens"],
                language="JavaScript",
                min_stars=20,
                license_types=["MIT", "Apache-2.0"]
            ),
            "ci_pipelines": SearchCriteria(
                keywords=["GitHub", "Actions", "dry-run", "rollback", "preview", "branch",
                         "deploy", "safe", "merge", "guard"],
                language=None,  # YAML/Shell agnostic
                min_stars=5,
                license_types=["MIT", "Apache-2.0"]
            ),
            "triage_bots": SearchCriteria(
                keywords=["issue", "triage", "bot", "machine", "learning", "classification",
                         "labeling", "workflows", "automation"],
                language="Python",
                min_stars=3,
                license_types=["MIT", "Apache-2.0"]
            )
        }
        
        # Seed repositories from the brief
        self.seed_repos = {
            "agentic_kernels": [
                "Qredence/Agentic-Kernel",
                "a-agmon/rs-graph-llm"
            ],
            "langgraph_workflows": [
                "box-community/ai-agent-langgraph-atlas-vector-search",
                "aws-samples/mistral-on-aws",
                "junfanz1/Cognito-LangGraph-RAG"
            ],
            "mobile_dashboards": [
                "TailAdmin/free-react-tailwind-admin-dashboard",
                "justboil/admin-one-react-tailwind",
                "horizon-ui/horizon-tailwind-react",
                "creativetimofficial/material-tailwind-dashboard-react"
            ],
            "ci_pipelines": [
                "github/branch-deploy",
                "github/safe-settings"
            ],
            "triage_bots": []  # Will search based on keywords
        }
    
    async def __aenter__(self):
        """Async context manager entry."""
        headers = {}
        if self.token:
            headers['Authorization'] = f'token {self.token}'
        headers['Accept'] = 'application/vnd.github.v3+json'
        
        self.session = aiohttp.ClientSession(headers=headers)
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        if self.session:
            await self.session.close()
    
    async def search_repositories(self, category: str, limit: int = 50) -> List[RepoMatch]:
        """Search repositories for a specific category."""
        if category not in self.search_configs:
            raise ValueError(f"Unknown search category: {category}")
        
        criteria = self.search_configs[category]
        seed_repos = self.seed_repos.get(category, [])
        
        # Start with seed repositories
        results = []
        for repo_name in seed_repos:
            try:
                repo_data = await self.get_repository_details(repo_name)
                if repo_data:
                    match = self._convert_to_repo_match(repo_data, base_score=0.9)
                    results.append(match)
            except Exception as e:
                logging.warning(f"Failed to fetch seed repo {repo_name}: {e}")
        
        # Search for additional repositories
        search_results = await self._search_github_api(criteria, limit - len(results))
        for repo_data in search_results:
            match = self._convert_to_repo_match(repo_data)
            results.append(match)
        
        # Sort by relevance score
        results.sort(key=lambda x: x.relevance_score, reverse=True)
        return results[:limit]
    
    async def get_repository_details(self, repo_name: str) -> Optional[Dict[str, Any]]:
        """Get detailed information about a specific repository."""
        if not self.session:
            raise RuntimeError("Session not initialized. Use async context manager.")
        
        url = f"{self.api_base}/repos/{repo_name}"
        
        try:
            async with self.session.get(url) as response:
                if response.status == 200:
                    return await response.json()
                elif response.status == 404:
                    logging.warning(f"Repository not found: {repo_name}")
                    return None
                else:
                    logging.error(f"API error for {repo_name}: {response.status}")
                    return None
        except Exception as e:
            logging.error(f"Failed to fetch {repo_name}: {e}")
            return None
    
    async def _search_github_api(self, criteria: SearchCriteria, limit: int) -> List[Dict[str, Any]]:
        """Search GitHub API with the given criteria."""
        if not self.session:
            raise RuntimeError("Session not initialized")
        
        # Build search query
        query_parts = []
        
        # Keywords
        if criteria.keywords:
            keyword_query = " OR ".join(f'"{keyword}"' for keyword in criteria.keywords[:5])  # Limit to avoid too long query
            query_parts.append(f"({keyword_query})")
        
        # Language filter
        if criteria.language:
            query_parts.append(f"language:{criteria.language}")
        
        # Stars filter
        if criteria.min_stars > 0:
            query_parts.append(f"stars:>={criteria.min_stars}")
        
        # Age filter
        if criteria.max_age_days > 0:
            cutoff_date = (datetime.now() - timedelta(days=criteria.max_age_days)).strftime("%Y-%m-%d")
            query_parts.append(f"pushed:>={cutoff_date}")
        
        # Fork filter
        if criteria.exclude_forks:
            query_parts.append("fork:false")
        
        # Archived filter
        if not criteria.include_archived:
            query_parts.append("archived:false")
        
        # License filter
        if criteria.license_types:
            license_query = " OR ".join(f"license:{license}" for license in criteria.license_types)
            query_parts.append(f"({license_query})")
        
        query = " ".join(query_parts)
        
        url = f"{self.api_base}/search/repositories"
        params = {
            'q': query,
            'sort': 'stars',
            'order': 'desc',
            'per_page': min(limit, 100)  # GitHub API limit
        }
        
        try:
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    return data.get('items', [])
                else:
                    logging.error(f"Search API error: {response.status}")
                    return []
        except Exception as e:
            logging.error(f"Search failed: {e}")
            return []
    
    def _convert_to_repo_match(self, repo_data: Dict[str, Any], base_score: float = 0.5) -> RepoMatch:
        """Convert GitHub API response to RepoMatch object."""
        # Calculate relevance score
        stars = repo_data.get('stargazers_count', 0)
        forks = repo_data.get('forks_count', 0)
        size = repo_data.get('size', 0)
        
        # Score based on popularity and activity
        popularity_score = min(stars / 100, 1.0) * 0.4
        activity_score = min(forks / 50, 1.0) * 0.2
        size_score = max(0, 1.0 - (size / 10000)) * 0.1  # Prefer smaller, focused repos
        
        relevance_score = base_score + popularity_score + activity_score + size_score
        
        # Determine integration potential
        stars_tier = "high" if stars > 100 else "medium" if stars > 20 else "low"
        
        return RepoMatch(
            full_name=repo_data['full_name'],
            description=repo_data.get('description', ''),
            language=repo_data.get('language', ''),
            stars=stars,
            forks=forks,
            last_updated=repo_data.get('updated_at', ''),
            license=repo_data.get('license', {}).get('spdx_id') if repo_data.get('license') else None,
            topics=repo_data.get('topics', []),
            size_kb=size,
            relevance_score=relevance_score,
            integration_potential=stars_tier,
            clone_url=repo_data['clone_url']
        )
    
    async def generate_search_report(self, categories: List[str] = None) -> Dict[str, Any]:
        """Generate comprehensive search report for specified categories."""
        if categories is None:
            categories = list(self.search_configs.keys())
        
        report = {
            "timestamp": datetime.now().isoformat(),
            "categories": {},
            "summary": {
                "total_repositories": 0,
                "high_potential": 0,
                "medium_potential": 0,
                "low_potential": 0
            }
        }
        
        for category in categories:
            print(f"🔍 Searching {category}...")
            matches = await self.search_repositories(category, limit=20)
            
            category_report = {
                "criteria": asdict(self.search_configs[category]),
                "seed_repositories": self.seed_repos.get(category, []),
                "matches": [asdict(match) for match in matches],
                "count": len(matches),
                "top_recommendations": [
                    {
                        "name": match.full_name,
                        "score": match.relevance_score,
                        "stars": match.stars,
                        "description": match.description[:100] + "..." if len(match.description) > 100 else match.description
                    }
                    for match in matches[:5]
                ]
            }
            
            report["categories"][category] = category_report
            report["summary"]["total_repositories"] += len(matches)
            
            # Count by potential
            for match in matches:
                if match.integration_potential == "high":
                    report["summary"]["high_potential"] += 1
                elif match.integration_potential == "medium":
                    report["summary"]["medium_potential"] += 1
                else:
                    report["summary"]["low_potential"] += 1
        
        return report

class IntegrationPlanner:
    """Plans integration strategy based on search results."""
    
    def __init__(self, search_results: Dict[str, Any]):
        self.search_results = search_results
    
    def generate_integration_plan(self) -> Dict[str, Any]:
        """Generate a prioritized integration plan."""
        plan = {
            "integration_phases": [],
            "resource_requirements": {},
            "timeline_estimate": {},
            "risk_assessment": {}
        }
        
        # Phase 1: High-impact, low-risk integrations
        phase1_repos = []
        for category, data in self.search_results["categories"].items():
            for match_data in data["matches"][:3]:  # Top 3 from each category
                if match_data["integration_potential"] == "high" and match_data["stars"] > 50:
                    phase1_repos.append({
                        "repository": match_data["full_name"],
                        "category": category,
                        "justification": f"High stars ({match_data['stars']}), active maintenance, proven usage"
                    })
        
        plan["integration_phases"].append({
            "phase": 1,
            "name": "Core Infrastructure Enhancement",
            "duration_weeks": 4,
            "repositories": phase1_repos,
            "focus": "Foundational capabilities with proven track record"
        })
        
        # Phase 2: Medium-risk, high-value integrations
        phase2_repos = []
        for category, data in self.search_results["categories"].items():
            for match_data in data["matches"][3:6]:  # Next 3 from each category
                if match_data["stars"] > 10:
                    phase2_repos.append({
                        "repository": match_data["full_name"],
                        "category": category,
                        "justification": f"Good community support ({match_data['stars']} stars), specialized functionality"
                    })
        
        plan["integration_phases"].append({
            "phase": 2,
            "name": "Feature Enhancement",
            "duration_weeks": 6,
            "repositories": phase2_repos,
            "focus": "Specialized features and improved user experience"
        })
        
        return plan

async def main():
    """Main execution function for GitHub search."""
    print("🚀 Abraham GitHub Repository Search System")
    print("=" * 60)
    
    # Initialize search engine
    async with GitHubSearchEngine() as search_engine:
        # Generate comprehensive search report
        report = await search_engine.generate_search_report()
        
        # Save search results
        os.makedirs("abraham/integrations/search_results", exist_ok=True)
        
        with open("abraham/integrations/search_results/github_search_report.json", "w") as f:
            json.dump(report, f, indent=2)
        
        # Generate integration plan
        planner = IntegrationPlanner(report)
        integration_plan = planner.generate_integration_plan()
        
        with open("abraham/integrations/search_results/integration_plan.json", "w") as f:
            json.dump(integration_plan, f, indent=2)
        
        # Print summary
        print(f"\n📊 Search Results Summary:")
        print(f"Total repositories found: {report['summary']['total_repositories']}")
        print(f"High potential: {report['summary']['high_potential']}")
        print(f"Medium potential: {report['summary']['medium_potential']}")
        print(f"Low potential: {report['summary']['low_potential']}")
        
        print(f"\n🎯 Top Recommendations by Category:")
        for category, data in report["categories"].items():
            print(f"\n{category.replace('_', ' ').title()}:")
            for rec in data["top_recommendations"][:3]:
                print(f"  • {rec['name']} ({rec['stars']} ⭐) - {rec['description']}")
        
        print(f"\n📋 Integration plan saved to:")
        print(f"  • Search report: abraham/integrations/search_results/github_search_report.json")
        print(f"  • Integration plan: abraham/integrations/search_results/integration_plan.json")

if __name__ == "__main__":
    asyncio.run(main())