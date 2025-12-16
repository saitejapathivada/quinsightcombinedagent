"""
Shared metrics extraction utility for Strands Agents.

Provides a common function to extract metrics from AgentResult objects
returned by Strands Agent invocations. This ensures consistent metrics
tracking across all agents in the system.
"""

import logging
from typing import Any, Dict

logger = logging.getLogger(__name__)


def extract_agent_metrics(response: Any) -> Dict[str, Any]:
    """
    Safely extract metrics from AgentResult object.
    
    This function safely accesses the metrics attribute from Strands AgentResult
    objects, handling cases where metrics might not be available or have different
    structures across SDK versions.
    
    Args:
        response: AgentResult object from Strands Agent invocation
        
    Returns:
        Dictionary with extracted metrics:
        {
            "total_duration": float,  # Total execution time in seconds
            "cycle_count": int,        # Number of event loop cycles
            "cycle_durations": List[float],  # Duration of each cycle
            "tokens": {
                "input": int,
                "output": int,
                "total": int
            },
            "latency_ms": float,      # Request latency in milliseconds
            "tool_metrics": Dict      # Tool-specific metrics if available
        }
        
        Returns empty dict if metrics are not available.
    """
    metrics_dict = {}
    
    try:
        if not hasattr(response, 'metrics'):
            logger.debug("AgentResult does not have metrics attribute")
            return metrics_dict
        
        metrics = response.metrics
        
        # Extract total duration
        if hasattr(metrics, 'total_duration'):
            metrics_dict['total_duration'] = metrics.total_duration
        elif hasattr(metrics, 'cycle_durations'):
            cycle_durations = metrics.cycle_durations
            if cycle_durations:
                metrics_dict['total_duration'] = sum(cycle_durations)
            else:
                metrics_dict['total_duration'] = 0.0
        else:
            metrics_dict['total_duration'] = 0.0
        
        # Extract cycle information
        if hasattr(metrics, 'cycle_durations'):
            cycle_durations = metrics.cycle_durations
            metrics_dict['cycle_count'] = len(cycle_durations) if cycle_durations else 0
            metrics_dict['cycle_durations'] = list(cycle_durations) if cycle_durations else []
        elif hasattr(metrics, 'total_cycles'):
            metrics_dict['cycle_count'] = metrics.total_cycles
            metrics_dict['cycle_durations'] = []
        else:
            metrics_dict['cycle_count'] = 0
            metrics_dict['cycle_durations'] = []
        
        # Extract token usage
        tokens = {}
        if hasattr(metrics, 'accumulated_usage'):
            usage = metrics.accumulated_usage
            if isinstance(usage, dict):
                tokens['input'] = usage.get('inputTokens', usage.get('input_tokens', 0))
                tokens['output'] = usage.get('outputTokens', usage.get('output_tokens', 0))
                tokens['total'] = usage.get('totalTokens', usage.get('total_tokens', 0))
            else:
                tokens = {'input': 0, 'output': 0, 'total': 0}
        else:
            tokens = {'input': 0, 'output': 0, 'total': 0}
        metrics_dict['tokens'] = tokens
        
        # Extract latency
        if hasattr(metrics, 'accumulated_metrics'):
            accumulated = metrics.accumulated_metrics
            if isinstance(accumulated, dict):
                metrics_dict['latency_ms'] = accumulated.get('latencyMs', accumulated.get('latency_ms', 0.0))
            else:
                metrics_dict['latency_ms'] = 0.0
        else:
            metrics_dict['latency_ms'] = 0.0
        
        # Extract tool metrics if available
        if hasattr(metrics, 'tool_metrics'):
            tool_metrics = metrics.tool_metrics
            if isinstance(tool_metrics, dict):
                # Convert tool metrics to serializable format
                serializable_tool_metrics = {}
                for tool_name, tool_metric in tool_metrics.items():
                    if hasattr(tool_metric, '__dict__'):
                        serializable_tool_metrics[tool_name] = {
                            'call_count': getattr(tool_metric, 'call_count', 0),
                            'success_count': getattr(tool_metric, 'success_count', 0),
                            'error_count': getattr(tool_metric, 'error_count', 0),
                            'total_time': getattr(tool_metric, 'total_time', 0.0),
                            'average_time': getattr(tool_metric, 'average_time', 0.0),
                            'success_rate': getattr(tool_metric, 'success_rate', 0.0)
                        }
                    else:
                        serializable_tool_metrics[tool_name] = tool_metric
                metrics_dict['tool_metrics'] = serializable_tool_metrics
            else:
                metrics_dict['tool_metrics'] = {}
        else:
            metrics_dict['tool_metrics'] = {}
        
    except Exception as e:
        logger.warning(f"Failed to extract agent metrics: {e}", exc_info=False)
        return metrics_dict
    
    return metrics_dict

