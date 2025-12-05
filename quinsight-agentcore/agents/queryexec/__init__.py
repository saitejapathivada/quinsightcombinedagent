"""
Query Execution Agent Module

This module provides the Query Execution Agent as a tool function for the Supervisor Agent,
following the Strands Agents SDK "Agents as Tools" pattern.

The Query Execution Agent converts natural language questions into SQL queries using
Claude 3 Sonnet via AWS Bedrock, performs LLM-based authorization validation, and securely
executes queries on Amazon Redshift provisioned cluster.

Architecture Flow:
    1. Receives grounding payload from Metadata Agent
    2. Generates SQL using QueryExec Agent instance with system prompts
    3. Validates SQL using LLM semantic authorization
    4. Executes authorized queries on Redshift via Lambda
    5. Returns structured results with data and metadata

Key Features:
    - Natural language to SQL conversion using Agent instance
    - LLM-based semantic authorization (understands CTEs, aliases, business logic)
    - Basic Python safety checks (SELECT-only, dangerous keyword blocking)
    - Secure execution on Redshift provisioned cluster
    - Comprehensive audit trail and performance metrics

Usage:
    from agents.queryexec import query_exec_agent_tool
    
    result = query_exec_agent_tool(
        user_question="Show me top vendors by revenue",
        grounding={"tables": [...], "columns": [...], "filters": [...]},
        execution_context={"max_rows": 100}
    )
"""

from agents.queryexec.tool import query_exec_agent_tool

__all__ = ['query_exec_agent_tool']

