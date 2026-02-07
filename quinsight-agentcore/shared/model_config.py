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
    "sql_generation": "anthropic.claude-3-5-sonnet-20241022-v2:0",
    "sql_authorization": "anthropic.claude-3-5-sonnet-20241022-v2:0",
    "metadata": "anthropic.claude-3-5-sonnet-20241022-v2:0",
    "visualization": "global.anthropic.claude-opus-4-5-20251101-v1:0",
    "summarization": "anthropic.claude-3-haiku-20240307-v1:0",  # Fast, cheap model for context summarization
    "unified": "global.anthropic.claude-opus-4-5-20251101-v1:0",  # Unified agent: handles SQL gen + viz in ~2 turns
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
    "summarization": {
        "haiku": "anthropic.claude-3-haiku-20240307-v1:0",
        "haiku_35": "anthropic.claude-3-5-haiku-20241022-v1:0",
        "nova_micro": "us.amazon.nova-micro-v1:0",  # Even cheaper alternative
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
    "anthropic.claude-3-haiku-20240307-v1:0": {
        "input": 0.25,   # $0.25 per 1M input tokens
        "output": 1.25   # $1.25 per 1M output tokens
    },
    "anthropic.claude-3-5-haiku-20241022-v1:0": {
        "input": 0.80,   # $0.80 per 1M input tokens
        "output": 4.00   # $4.00 per 1M output tokens
    },
    "us.amazon.nova-micro-v1:0": {
        "input": 0.035,  # $0.035 per 1M input tokens
        "output": 0.14   # $0.14 per 1M output tokens
    },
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
    # Conversation summarization - uses dedicated model to summarize context when limit is hit
    # This prevents concurrent invocation errors by using a separate agent for summarization
    "conversation_summarization": True,  # Enable context summarization
    "summarization_ratio": 0.3,  # Summarize ~30% of older messages (0.1 - 0.8)
    "preserve_recent_messages": 10,  # Always keep last 10 messages verbatim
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

    # Check legacy env vars for backward compatibility (only for legacy agents)
    if agent_name == "visualization" and os.getenv("CLAUDE_MODEL_ID"):
        return os.getenv("CLAUDE_MODEL_ID")
    if agent_name not in ("visualization", "unified", "summarization") and os.getenv("BEDROCK_MODEL_ID"):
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


def get_summarization_model():
    """Get model ID for conversation summarization."""
    return get_model("summarization")


def get_unified_model():
    """Get model ID for the unified analytics agent."""
    return get_model("unified")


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


def get_conversation_summarization_enabled():
    """
    Get whether conversation summarization is enabled.

    When enabled, uses a dedicated lightweight model (e.g., Claude Haiku) to
    summarize conversation history when context limits are approached. This
    prevents concurrent invocation errors by using a separate agent.

    Environment variable: ENABLE_CONVERSATION_SUMMARIZATION (true/false)
    """
    env_value = os.getenv("ENABLE_CONVERSATION_SUMMARIZATION")
    if env_value is not None:
        return env_value.lower() in ('true', '1', 'yes', 'on')
    return FEATURES.get("conversation_summarization", True)


def get_summarization_ratio():
    """
    Get the ratio of messages to summarize when reducing context.

    Value is clamped between 0.1 and 0.8. Higher values = more aggressive
    summarization (more messages summarized, fewer kept verbatim).

    Environment variable: SUMMARIZATION_RATIO (float, e.g., "0.3")
    """
    env_value = os.getenv("SUMMARIZATION_RATIO")
    if env_value is not None:
        try:
            ratio = float(env_value)
            return max(0.1, min(0.8, ratio))  # Clamp between 0.1 and 0.8
        except ValueError:
            pass
    return FEATURES.get("summarization_ratio", 0.3)


def get_preserve_recent_messages():
    """
    Get the number of recent messages to always preserve verbatim.

    These messages are never summarized, ensuring recent context is
    always available to the agent.

    Environment variable: PRESERVE_RECENT_MESSAGES (integer)
    """
    env_value = os.getenv("PRESERVE_RECENT_MESSAGES")
    if env_value is not None:
        try:
            return max(1, int(env_value))
        except ValueError:
            pass
    return FEATURES.get("preserve_recent_messages", 10)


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
