"""
Query Execution Agent Module

This module provides the Query Execution Agent as a tool function that can be used
by the Supervisor Agent following the Strands Agents SDK "Agents as Tools" pattern.

The query execution agent converts natural language questions into SQL queries and
securely executes them on Amazon Redshift provisioned cluster with comprehensive authorization.
"""

from agents.queryexec.tool import query_exec_agent_tool

__all__ = ['query_exec_agent_tool']

