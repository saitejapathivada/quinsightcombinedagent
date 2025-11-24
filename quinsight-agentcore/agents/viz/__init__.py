"""
Visualization Agent Module

This module provides the Visualization Agent as a tool function that can be used
by the Supervisor Agent following the Strands Agents SDK "Agents as Tools" pattern.

The visualization agent generates Recharts-compatible visualizations from SQL query results,
including KPIs, insights, and recommendations.
"""

from agents.viz.tool import visualization_agent_tool

__all__ = ['visualization_agent_tool']

