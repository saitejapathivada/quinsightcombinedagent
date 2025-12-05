"""
Shared utilities and common functionality used across agents and services.

Note: Imports are lazy to avoid circular dependencies and heavy imports.
Import specific modules as needed:
    from shared.models import ModelConfig
    from shared.redshift import execute_query
"""

__all__ = ["execute_query", "ModelConfig"]

# Lazy imports - only import when actually used
# This avoids importing boto3 and other heavy dependencies when not needed
def __getattr__(name):
    """Lazy import handler."""
    if name == 'execute_query':
        from shared.redshift import execute_query
        return execute_query
    elif name == 'ModelConfig':
        from shared.models import ModelConfig
        return ModelConfig
    raise AttributeError(f"module '{__name__}' has no attribute '{name}'")

