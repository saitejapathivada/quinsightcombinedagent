"""
Query Execution Agent Module

This module provides the Query Execution Agent as a tool function for the Supervisor Agent,
following the Strands Agents SDK "Agents as Tools" pattern.

The Query Execution Agent converts natural language questions into SQL queries using
Claude 3 Sonnet via AWS Bedrock, performs comprehensive authorization checks, and securely
executes queries on Amazon Redshift provisioned cluster.

Key Features:
    - Natural language to SQL conversion using LLM
    - Hybrid authorization (Python rules + LLM semantic validation)
    - Secure execution on Redshift provisioned cluster
    - Comprehensive audit trail and performance metrics

Usage:
    from agents.queryexec import query_exec_agent_tool
    
    result = query_exec_agent_tool(
        user_question="Show me top vendors by revenue",
        metadata_context={"allowed_tables": [...]},
        execution_context={"max_rows": 100}
    )
"""

from agents.queryexec.tool import query_exec_agent_tool

__all__ = ['query_exec_agent_tool']

