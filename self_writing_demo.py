#!/usr/bin/env python3
"""
Abraham Self-Writing Demonstration Script
Shows the autonomous script generation capabilities.
"""

import requests
import json
import time

def demo_self_writing():
    """Demonstrate Abraham's autonomous script generation capabilities."""
    
    base_url = "http://localhost:5000/api"
    
    print("🧠 Abraham Self-Writing Script Generation Demo")
    print("=" * 50)
    
    # Test cases for different types of scripts
    test_specs = [
        {
            "name": "Simple Utility Function",
            "spec": "Create a function that calculates the factorial of a number"
        },
        {
            "name": "API Endpoint",
            "spec": "Create a Flask API endpoint for user authentication with POST /auth/login"
        },
        {
            "name": "Data Processor",
            "spec": "Create a data processor for CSV file analysis with statistics"
        },
        {
            "name": "Automation Script",
            "spec": "Create an automation script for backing up files to a specified directory"
        }
    ]
    
    for i, test in enumerate(test_specs, 1):
        print(f"\n🔥 Test {i}: {test['name']}")
        print(f"Specification: {test['spec']}")
        
        # Trigger script generation
        response = requests.post(f"{base_url}/healthz", 
                               json={"spec": test['spec']},
                               headers={"Content-Type": "application/json"})
        
        if response.status_code == 200:
            result = response.json()
            run_id = result['run_id']
            print(f"✅ Generation started - Run ID: {run_id}")
            
            # Wait for completion
            for _ in range(10):  # Max 10 seconds wait
                time.sleep(1)
                status_response = requests.get(f"{base_url}/runs/{run_id}")
                if status_response.status_code == 200:
                    run_data = status_response.json()['run']
                    status = run_data['status']
                    print(f"   Status: {status}")
                    
                    if status == 'completed':
                        print("✅ Script generated successfully!")
                        
                        # Get artifacts
                        artifacts_response = requests.get(f"{base_url}/runs/{run_id}/artifacts")
                        if artifacts_response.status_code == 200:
                            artifacts = artifacts_response.json()['artifacts']
                            if artifacts:
                                script_content = artifacts[0]['content']
                                print(f"   Script length: {len(script_content)} characters")
                                print(f"   Script preview: {script_content[:100]}...")
                        break
                    elif status == 'failed':
                        print("❌ Script generation failed")
                        break
            else:
                print("⏰ Timeout waiting for completion")
        else:
            print(f"❌ Failed to start generation: {response.status_code}")
    
    # Show overall system status
    print(f"\n📊 System Status:")
    runs_response = requests.get(f"{base_url}/runs")
    if runs_response.status_code == 200:
        runs_data = runs_response.json()
        total_runs = runs_data['total']
        completed_runs = len([r for r in runs_data['runs'] if r['status'] == 'completed'])
        print(f"   Total runs: {total_runs}")
        print(f"   Completed: {completed_runs}")
        print(f"   Success rate: {(completed_runs/total_runs*100):.1f}%" if total_runs > 0 else "   Success rate: N/A")

if __name__ == "__main__":
    try:
        demo_self_writing()
    except requests.exceptions.ConnectionError:
        print("❌ Error: Could not connect to Abraham API server")
        print("   Make sure the server is running on http://localhost:5000")
    except Exception as e:
        print(f"❌ Error: {str(e)}")