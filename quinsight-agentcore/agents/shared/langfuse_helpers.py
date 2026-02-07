"""
Shared Langfuse Helper Functions

De-duplicated Langfuse utility functions used across all agent modules.
Provides standardized error tracking, flush with timeout, and child span creation.

Previously these functions were duplicated in:
- agents/metadata/tool.py
- agents/queryexec/tool.py
- agents/queryexec/query_executor.py
- agents/viz/tool.py
- agents/supervisor/strands_agent.py
"""

import logging
import threading
from typing import Any, Optional
from contextlib import contextmanager

logger = logging.getLogger(__name__)

# Import Langfuse client (singleton)
try:
    from observability.langfuse_config import get_langfuse_client
    langfuse_client = get_langfuse_client()
except ImportError:
    logger.warning("Failed to import Langfuse, tracing will be disabled")
    langfuse_client = None


def update_span_with_error(
    span: Any,
    error: Exception,
    error_message: Optional[str] = None,
    component: str = "agent",
    **kwargs
) -> None:
    """
    Update a Langfuse span with error status for filtering in Langfuse UI.

    Sets level="ERROR" and status_message for proper error tracking.

    Args:
        span: Langfuse span object (can be None)
        error: Exception object or error string
        error_message: Optional human-readable error message
        component: Component name for logging context
        **kwargs: Additional fields to include in output/metadata
    """
    if not span:
        return

    try:
        error_str = str(error) if error else error_message or "Unknown error"
        error_type = type(error).__name__ if isinstance(error, Exception) else "Error"

        update_kwargs = {
            "level": "ERROR",
            "status_message": error_str[:500],
            "output": {
                "error": error_str,
                "error_type": error_type,
                **kwargs
            }
        }

        if hasattr(span, 'update'):
            span.update(**update_kwargs)
        elif hasattr(span, 'update_trace'):
            span.update_trace(**update_kwargs)

    except Exception as update_err:
        logger.warning(
            "Failed to update span with error",
            extra={
                "component": component,
                "error": str(update_err),
                "event": "span_error_update_failed"
            },
            exc_info=True
        )


def flush_langfuse_with_timeout(timeout: float = 2.0, component: str = "agent") -> bool:
    """
    Flush Langfuse with timeout to prevent blocking in serverless environments.

    Args:
        timeout: Maximum time to wait for flush (default 2 seconds)
        component: Component name for logging context

    Returns:
        True if flush succeeded, False if timeout or error
    """
    if not langfuse_client:
        return False

    try:
        flush_complete = threading.Event()
        flush_error = [None]

        def _flush():
            try:
                langfuse_client.flush()
                flush_complete.set()
            except Exception as e:
                flush_error[0] = e
                flush_complete.set()

        flush_thread = threading.Thread(target=_flush, daemon=True)
        flush_thread.start()
        flush_thread.join(timeout=timeout)

        if flush_error[0]:
            raise flush_error[0]

        if not flush_complete.is_set():
            logger.warning(
                "Langfuse flush timed out",
                extra={
                    "component": component,
                    "timeout_seconds": timeout,
                    "event": "langfuse_flush_timeout"
                }
            )
            return False

        return True

    except Exception as flush_err:
        logger.warning(
            "Failed to flush Langfuse",
            extra={
                "component": component,
                "error": str(flush_err),
                "event": "langfuse_flush_failed"
            }
        )
        return False


@contextmanager
def child_span(parent_span, name: str, *, span_type: str = "span", component: str = "agent", **span_kwargs):
    """
    Safely create a Langfuse child span for building trace hierarchies.

    Handles cases where Langfuse is disabled or throws errors gracefully.
    Records child span failures in parent span metadata for visibility.

    Args:
        parent_span: Parent Langfuse span object (can be None)
        name: Name for the child span
        span_type: Type of span ("span", "generation", "tool")
        component: Component name for logging context
        **span_kwargs: Additional arguments passed to span creation
    """
    if not parent_span:
        yield None
        return

    child = None
    try:
        if hasattr(parent_span, "start_observation"):
            child = parent_span.start_observation(
                name=name,
                as_type=span_type,
                **span_kwargs,
            )
        else:
            child = parent_span.start_span(name=name, **span_kwargs)
    except Exception as err:
        logger.warning(
            "Failed to start child span",
            extra={
                "component": component,
                "span_name": name,
                "error": str(err),
                "event": "child_span_creation_failed"
            },
            exc_info=True
        )

        # Record child span failure in parent span metadata
        if parent_span and hasattr(parent_span, 'update'):
            try:
                parent_metadata = getattr(parent_span, 'metadata', {}) or {}
                if not isinstance(parent_metadata, dict):
                    parent_metadata = {}

                child_failures = parent_metadata.get('child_span_failures', [])
                child_failures.append({
                    "span_name": name,
                    "error": str(err),
                    "error_type": type(err).__name__
                })
                parent_metadata['child_span_failures'] = child_failures
                parent_span.update(metadata=parent_metadata)
            except Exception as meta_err:
                logger.debug(
                    "Failed to record child span failure in parent",
                    extra={
                        "component": component,
                        "error": str(meta_err),
                        "event": "parent_metadata_update_failed"
                    }
                )

        child = None

    try:
        yield child
    finally:
        if child:
            try:
                child.end()
            except Exception as err:
                logger.warning(
                    "Failed to end child span",
                    extra={
                        "component": component,
                        "span_name": name,
                        "error": str(err),
                        "event": "child_span_end_failed"
                    },
                    exc_info=True
                )
