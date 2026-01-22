"""
Model Configuration - Single Source of Truth

Simple config file with model IDs for each agent.
Edit the MODELS dict below to change model assignments.
"""

import os

# =============================================================================
# MODEL CONFIGURATION - Edit this to change models
# =============================================================================

# MODELS = {
#     "supervisor": "us.anthropic.claude-3-7-sonnet-20250219-v1:0",
#     "sql_generation": "us.anthropic.claude-3-7-sonnet-20250219-v1:0",
#     "sql_authorization": "us.anthropic.claude-3-7-sonnet-20250219-v1:0",
#     "metadata": "us.anthropic.claude-3-7-sonnet-20250219-v1:0",
#     "visualization": "us.anthropic.claude-3-7-sonnet-20250219-v1:0",
# }
# MODELS = {
#     "supervisor": "global.anthropic.claude-sonnet-4-20250514-v1:0",
#     "sql_generation": "global.anthropic.claude-sonnet-4-20250514-v1:0",
#     "sql_authorization": "global.anthropic.claude-sonnet-4-20250514-v1:0",
#     "metadata": "global.anthropic.claude-sonnet-4-20250514-v1:0",
#     "visualization": "global.anthropic.claude-sonnet-4-20250514-v1:0",
# }
MODELS = {
    "supervisor": "global.anthropic.claude-opus-4-5-20251101-v1:0",
    "sql_generation": "global.anthropic.claude-opus-4-5-20251101-v1:0",
    "sql_authorization": "global.anthropic.claude-opus-4-5-20251101-v1:0",
    "metadata": "global.anthropic.claude-opus-4-5-20251101-v1:0",
    "visualization": "global.anthropic.claude-opus-4-5-20251101-v1:0",
}

# Alternative models (for easy switching)
ALTERNATIVES = {
    "visualization": {
        "claude": "anthropic.claude-3-5-sonnet-20241022-v2:0",
        "mistral_fast": "mistral.mixtral-8x7b-instruct-v0:1",
        "claude_fast": "anthropic.claude-3-haiku-20240307-v1:0",
    },
    "sql_generation": {
        "mistral": "mistral.mistral-large-2407-v1:0",
        "claude_opus": "anthropic.claude-3-opus-20240229-v1:0",
    },
}

# =============================================================================
# BEDROCK COST CONFIGURATION - Pricing per 1M tokens
# =============================================================================
# Prices are stored per 1M tokens and converted to per-token in helper functions

BEDROCK_COST = {
    "us.meta.llama4-scout-17b-instruct-v1:0": {
        "input": 0.15,   # $0.15 per 1M input tokens
        "output": 0.15   # $0.15 per 1M output tokens
    },
    # Add other models as needed
    # "anthropic.claude-3-5-sonnet-20240620-v1:0": {
    #     "input": 0.15,  # $0.15 per 1M input tokens
    #     "output": 0.15  # $0.15 per 1M output tokens
    # },
}

# =============================================================================
# FEATURE FLAGS - Edit this to enable/disable features
# =============================================================================

FEATURES = {
    "viz_heuristics": False,  # Enable/disable heuristics layer in visualization agent
    # Enable/disable SQL validation (LLM semantic validation)
    "sql_validation": False,
    # Extended thinking - enables Claude's internal reasoning (like ChatGPT o1)
    # When enabled, model shows its thought process before taking actions
    "extended_thinking": True,  # Enable by default for organic AI reasoning
    "extended_thinking_budget": 4096,  # Token budget for thinking (min: 1024)
}

# =============================================================================
# Helper Functions (don't need to edit below)
# =============================================================================


def get_model(agent_name):
    """Get model ID for an agent with environment variable override."""
    # Check agent-specific env var first
    env_var = f"{agent_name.upper()}_MODEL_ID"
    if os.getenv(env_var):
        return os.getenv(env_var)

    # Check legacy env vars for backward compatibility
    if agent_name == "visualization" and os.getenv("CLAUDE_MODEL_ID"):
        return os.getenv("CLAUDE_MODEL_ID")
    if agent_name != "visualization" and os.getenv("BEDROCK_MODEL_ID"):
        return os.getenv("BEDROCK_MODEL_ID")

    # Return from config
    return MODELS[agent_name]


def get_supervisor_model():
    return get_model("supervisor")


def get_sql_generation_model():
    return get_model("sql_generation")


def get_sql_authorization_model():
    return get_model("sql_authorization")


def get_metadata_model():
    return get_model("metadata")


def get_visualization_model():
    return get_model("visualization")


def get_all_models():
    """Get all current model assignments."""
    return {agent: get_model(agent) for agent in MODELS.keys()}


def get_all_model_ids():
    """Get list of all unique model IDs (for IAM permissions)."""
    model_ids = set(MODELS.values())
    for alternatives in ALTERNATIVES.values():
        model_ids.update(alternatives.values())
    return sorted(list(model_ids))


def get_model_arns(region="us-west-2"):
    """Get IAM ARNs for all models."""
    return [
        f"arn:aws:bedrock:{region}::foundation-model/{model_id}"
        for model_id in get_all_model_ids()
    ]


def get_viz_heuristics_enabled():
    """Get whether visualization heuristics layer is enabled."""
    # Check environment variable first (allows runtime override)
    env_value = os.getenv("ENABLE_VIZ_HEURISTICS")
    if env_value is not None:
        return env_value.lower() in ('true', '1', 'yes', 'on')
    # Return from config
    return FEATURES.get("viz_heuristics", True)


def get_sql_validation_enabled():
    """Get whether SQL validation (LLM semantic validation) is enabled."""
    # Check environment variable first (allows runtime override)
    env_value = os.getenv("ENABLE_SQL_VALIDATION")
    if env_value is not None:
        return env_value.lower() in ('true', '1', 'yes', 'on')
    # Return from config
    return FEATURES.get("sql_validation", True)


def get_extended_thinking_enabled():
    """
    Get whether extended thinking (Claude's internal reasoning) is enabled.

    When enabled, the model shows its thought process before taking actions,
    similar to ChatGPT o1's "thinking" feature. This provides organic AI
    reasoning visibility to users.

    Environment variable: ENABLE_EXTENDED_THINKING (true/false)
    """
    env_value = os.getenv("ENABLE_EXTENDED_THINKING")
    if env_value is not None:
        return env_value.lower() in ('true', '1', 'yes', 'on')
    return FEATURES.get("extended_thinking", False)


def get_extended_thinking_budget():
    """
    Get the token budget for extended thinking.

    This controls how many tokens the model can use for its internal
    reasoning process. Minimum is 1024 tokens.

    Environment variable: EXTENDED_THINKING_BUDGET (integer)
    """
    env_value = os.getenv("EXTENDED_THINKING_BUDGET")
    if env_value is not None:
        try:
            budget = int(env_value)
            return max(1024, budget)  # Ensure minimum of 1024
        except ValueError:
            pass
    return FEATURES.get("extended_thinking_budget", 4096)


def get_bedrock_cost_per_token(model_id):
    """
    Get cost per token for a Bedrock model.

    Args:
        model_id: Bedrock model ID (e.g., "us.meta.llama4-scout-17b-instruct-v1:0")

    Returns:
        Dictionary with "input" and "output" cost per token (as float)
        Returns default costs if model not found in config

    Example:
        cost = get_bedrock_cost_per_token("us.meta.llama4-scout-17b-instruct-v1:0")
        # Returns: {"input": 0.00000015, "output": 0.00000015}
        # ($0.15 per 1M tokens = $0.00000015 per token)
    """
    # Get cost per 1M tokens from config
    cost_per_1m = BEDROCK_COST.get(model_id)

    # Default fallback (same as llama4-scout if model not found)
    if not cost_per_1m:
        default_model = "us.meta.llama4-scout-17b-instruct-v1:0"
        cost_per_1m = BEDROCK_COST.get(default_model, {
            "input": 0.15,
            "output": 0.15
        })

    # Convert from per-1M-token to per-token
    return {
        "input": cost_per_1m["input"] / 1_000_000,   # Convert to per-token
        "output": cost_per_1m["output"] / 1_000_000  # Convert to per-token
    }
