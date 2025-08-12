"""
GitHub Repository Absorber Module for Abraham
Analyzes repositories for metadata, licenses, and generates summaries
"""

import json
import requests
import os
from datetime import datetime
from typing import List, Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)

class GitHubRepoAbsorber:
    """GitHub repository analyzer with metadata extraction and NLP summaries"""
    
    def __init__(self, github_token: Optional[str] = None):
        self.github_token = github_token or os.getenv('GITHUB_TOKEN')
        self.headers = {
            'Authorization': f'token {self.github_token}' if self.github_token else {},
            'Accept': 'application/vnd.github.v3+json'
        }
        self.results_file = "data/github_repos.json"
        os.makedirs("data", exist_ok=True)
    
    def absorb_repositories(self, repo_urls: List[str]) -> List[Dict[str, Any]]:
        """Analyze multiple repositories and extract metadata"""
        results = []
        
        for url in repo_urls:
            try:
                repo_data = self._analyze_single_repo(url)
                results.append(repo_data)
                logger.info(f"Successfully analyzed: {url}")
                
            except Exception as e:
                error_entry = {
                    "repo_url": url,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat(),
                    "status": "failed"
                }
                results.append(error_entry)
                logger.error(f"Failed to analyze {url}: {str(e)}")
        
        # Save results
        self._save_results(results)
        return results
    
    def _analyze_single_repo(self, repo_url: str) -> Dict[str, Any]:
        """Analyze a single repository"""
        # Extract owner/repo from URL
        parts = repo_url.replace('https://github.com/', '').split('/')
        if len(parts) < 2:
            raise ValueError(f"Invalid GitHub URL: {repo_url}")
        
        owner, repo = parts[0], parts[1]
        api_url = f"https://api.github.com/repos/{owner}/{repo}"
        
        # Fetch repository metadata
        response = requests.get(api_url, headers=self.headers)
        if response.status_code != 200:
            raise Exception(f"GitHub API error: {response.status_code}")
        
        repo_data = response.json()
        
        # Get license information
        license_info = "None"
        if repo_data.get('license'):
            license_info = repo_data['license']['name']
        
        # Get README content for summary
        readme_summary = self._get_readme_summary(owner, repo)
        
        # Check if repo has specific technologies
        languages = self._get_languages(owner, repo)
        
        return {
            "repo_url": repo_url,
            "name": repo_data['name'],
            "description": repo_data.get('description', ''),
            "license": license_info,
            "languages": languages,
            "stars": repo_data['stargazers_count'],
            "forks": repo_data['forks_count'],
            "summary": readme_summary,
            "created_at": repo_data['created_at'],
            "updated_at": repo_data['updated_at'],
            "timestamp": datetime.now().isoformat(),
            "status": "success"
        }
    
    def _get_readme_summary(self, owner: str, repo: str) -> List[str]:
        """Extract key points from README"""
        try:
            readme_url = f"https://api.github.com/repos/{owner}/{repo}/readme"
            response = requests.get(readme_url, headers=self.headers)
            
            if response.status_code == 200:
                readme_data = response.json()
                content = requests.get(readme_data['download_url']).text
                
                # Simple summary extraction (first 5 lines that look meaningful)
                lines = content.split('\n')
                summary_lines = []
                
                for line in lines:
                    line = line.strip()
                    if line and not line.startswith('#') and len(line) > 20:
                        summary_lines.append(line[:100])  # Truncate long lines
                        if len(summary_lines) >= 5:
                            break
                
                return summary_lines
            
        except Exception as e:
            logger.warning(f"Could not fetch README for {owner}/{repo}: {str(e)}")
        
        return ["README not available or could not be processed"]
    
    def _get_languages(self, owner: str, repo: str) -> Dict[str, int]:
        """Get programming languages used in the repository"""
        try:
            langs_url = f"https://api.github.com/repos/{owner}/{repo}/languages"
            response = requests.get(langs_url, headers=self.headers)
            
            if response.status_code == 200:
                return response.json()
                
        except Exception as e:
            logger.warning(f"Could not fetch languages for {owner}/{repo}: {str(e)}")
        
        return {}
    
    def _save_results(self, results: List[Dict[str, Any]]):
        """Save analysis results to file"""
        try:
            with open(self.results_file, 'w') as f:
                json.dump(results, f, indent=2)
            logger.info(f"Results saved to {self.results_file}")
        except Exception as e:
            logger.error(f"Failed to save results: {str(e)}")
    
    def generate_docker_config(self, repo_data: Dict[str, Any]) -> str:
        """Generate basic Dockerfile for repository"""
        languages = repo_data.get('languages', {})
        
        if 'Python' in languages:
            dockerfile = """FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["python", "main.py"]"""
        elif 'JavaScript' in languages:
            dockerfile = """FROM node:18-alpine
WORKDIR /app
COPY package*.json ./
RUN npm install
COPY . .
EXPOSE 3000
CMD ["npm", "start"]"""
        else:
            dockerfile = """FROM ubuntu:22.04
WORKDIR /app
COPY . .
RUN apt-get update && apt-get install -y build-essential
CMD ["./start.sh"]"""
        
        return dockerfile

# Initialize absorber
github_absorber = GitHubRepoAbsorber()