"""
Main entry point for Quinsight AgentCore Supervisor Agent

This file allows you to run the Supervisor Agent locally using:
    python main.py

Or in development mode with the AgentCore CLI:
    agentcore dev
"""

import sys
import os
from pathlib import Path

# Ensure project root is on Python path for imports
project_root = Path(__file__).parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

# Import the BedrockAgentCoreApp from the supervisor agent
from agents.supervisor.strands_agent import app

if __name__ == "__main__":
    """
    Run the BedrockAgentCoreApp server locally.
    
    This starts a local development server that mimics the AgentCore Runtime environment.
    The server will be available at http://localhost:8080 by default.
    
    To test the agent:
    1. Keep this running in one terminal
    2. In another terminal, use curl or HTTP client to POST requests:
       
       curl -X POST http://localhost:8080 \
         -H "Content-Type: application/json" \
         -d '{"question": "show me revenue for January 1, 2025 to January 23, 2025"}'
    
    Or use the test scripts:
       python scripts/test_pipeline_streaming_local.py "your question here"
    """
    print("=" * 80)
    print("Starting Quinsight Supervisor Agent (Bedrock AgentCore)")
    print("=" * 80)
    print(f"Project root: {project_root}")
    print(f"Python path: {sys.path[:3]}...")  # Show first 3 entries
    print("=" * 80)
    print("\n🚀 Server starting...")
    print("📡 Listening on http://localhost:8080 (default)")
    print("\n💡 Test the agent by making POST requests to http://localhost:8080")
    print("   Example payload: {'question': 'show me revenue for last month'}")
    print("\n⏹️  Press Ctrl+C to stop the server\n")
    print("=" * 80)
    
    # Run the BedrockAgentCoreApp server
    # This starts the HTTP server that handles AgentCore Runtime requests
    app.run()
