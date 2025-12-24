"""
LLM Cost Calculator - Llama 4 Scout 17B with Session-Level Accumulation

Based on official AWS Bedrock pricing: https://aws.amazon.com/bedrock/pricing/
Model: Llama 4 Scout 17B (us.meta.llama4-scout-17b-instruct-v1:0)
Region: us-west-2 (Oregon)
Pricing: $0.00017 per 1K input tokens, $0.00066 per 1K output tokens
"""

from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, Any, Optional

def to_decimal(value) -> Decimal:
    """Convert value to Decimal safely."""
    if isinstance(value, Decimal):
        return value
    if value is None:
        return Decimal('0')
    return Decimal(str(value))


# LLM PRICING - Llama 4 Scout 17B (us-west-2)
LLAMA4_SCOUT_PRICING = {
    "input": Decimal("0.00017"),   # $0.00017 per 1K input tokens
    "output": Decimal("0.00066"),  # $0.00066 per 1K output tokens
}


# Session-level cost tracking (in-memory dictionary)
_session_costs: Dict[str, Decimal] = {}


def calculate_llm_cost(
    input_tokens: int,
    output_tokens: int
) -> Decimal:
    """
    Calculate LLM cost for a single question using per-1K token pricing.
    
    Formula: (tokens / 1000) * price_per_1k_tokens
    
    Args:
        input_tokens: Number of input tokens
        output_tokens: Number of output tokens
        
    Returns:
        Cost in USD (rounded to 5 decimal places)
    """
    input_cost = (to_decimal(input_tokens) / Decimal("1000")) * LLAMA4_SCOUT_PRICING["input"]
    output_cost = (to_decimal(output_tokens) / Decimal("1000")) * LLAMA4_SCOUT_PRICING["output"]
    
    total = input_cost + output_cost
    return total.quantize(Decimal('0.00001'), rounding=ROUND_HALF_UP)


def calculate_and_accumulate_session_cost(
    agent_metrics_combined: Dict[str, Any],
    session_id: Optional[str] = None
) -> Optional[Dict[str, str]]:
    """
    Calculate LLM cost and accumulate at session level.
    
    Returns both llm_cost and session_total (same value for now since only LLM is tracked).
    
    For Question 1: llm_cost = session_total = Q1
    For Question 2: llm_cost = session_total = Q1+Q2
    For Question 3: llm_cost = session_total = Q1+Q2+Q3
    
    Args:
        agent_metrics_combined: Dictionary from _combine_agent_metrics() containing:
            {
                "total_tokens": {
                    "input": int,
                    "output": int,
                    "total": int
                },
                ...
            }
        session_id: Session identifier (optional, from X-Amzn-Bedrock-AgentCore-Runtime-Session-Id header)
        
    Returns:
        Dictionary with cost information:
        {
            "llm_cost": str,        # Cumulative LLM cost formatted as "$X.XXXXX"
            "session_total": str    # Session total (same as llm_cost for now)
        }
        Returns None if tokens not available
    """
    if not agent_metrics_combined:
        return None
    
    total_tokens = agent_metrics_combined.get("total_tokens", {})
    if not isinstance(total_tokens, dict):
        return None
    
    input_tokens = total_tokens.get("input", 0) or 0
    output_tokens = total_tokens.get("output", 0) or 0
    
    if input_tokens == 0 and output_tokens == 0:
        return None
    
    # Calculate cost for current question
    current_question_cost = calculate_llm_cost(input_tokens, output_tokens)
    
    # If session_id provided, accumulate across session
    if session_id:
        if session_id not in _session_costs:
            _session_costs[session_id] = Decimal('0')
        
        # Add current question cost to session total
        _session_costs[session_id] += current_question_cost
        session_total = _session_costs[session_id]
    else:
        # No session_id - just current question cost
        session_total = current_question_cost
    
    cost_formatted = f"${session_total:.5f}"
    
    return {
        "llm_cost": cost_formatted,
        "session_total": cost_formatted
    }


def reset_session_cost(session_id: str):
    """
    Reset accumulated cost for a session.
    
    Useful for testing or when a session ends.
    
    Args:
        session_id: Session identifier to reset
    """
    if session_id in _session_costs:
        del _session_costs[session_id]


def get_session_cost(session_id: str) -> Optional[Decimal]:
    """
    Get current accumulated cost for a session (for testing/debugging).
    
    Args:
        session_id: Session identifier
        
    Returns:
        Current session cost as Decimal, or None if session not found
    """
    return _session_costs.get(session_id)

