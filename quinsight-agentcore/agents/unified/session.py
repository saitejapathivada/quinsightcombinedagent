"""
Session Context Manager for the Unified Agent

Manages conversation context across multiple interactions within a session.
Stores previous Q&A summaries for follow-up question context injection,
and agent messages for conversation continuity.

Uses the same in-memory pattern as the supervisor handler with LRU cleanup.
"""

import logging
import time
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# Maximum number of sessions to cache before LRU cleanup
_MAX_SESSION_CACHE_SIZE = 1000

# In-memory session store
_session_state: Dict[str, Dict[str, Any]] = {}


class SessionManager:
    """
    Manages session state for the unified agent.

    Each session stores:
    - interactions: List of previous Q&A summaries for context injection
    - messages: Agent conversation messages for continuity
    - last_accessed: Timestamp for LRU eviction
    """

    @staticmethod
    def get_or_create(session_id: str) -> Dict[str, Any]:
        """
        Get or create session state for a session ID.

        Args:
            session_id: Unique session identifier

        Returns:
            Session state dictionary
        """
        if not session_id:
            import uuid
            session_id = str(uuid.uuid4())
        if session_id not in _session_state:
            _session_state[session_id] = {
                "interactions": [],
                "messages": [],
                "last_accessed": time.time(),
                "created_at": time.time()
            }
            logger.info(
                "Created new session",
                extra={
                    "component": "unified_session",
                    "session_id": (session_id or "none")[:8],
                    "event": "session_created"
                }
            )
            # LRU cleanup if cache is too large
            _cleanup_sessions()
        else:
            _session_state[session_id]["last_accessed"] = time.time()

        return _session_state[session_id]

    @staticmethod
    def save_interaction(
        session_id: str,
        question: str,
        sql: Optional[str],
        result_summary: str
    ) -> None:
        """
        Store a Q&A interaction for follow-up context.

        Args:
            session_id: Unique session identifier
            question: The user's natural language question
            sql: The generated SQL query (or None if FAQ/greeting)
            result_summary: Brief summary of the results
        """
        session = SessionManager.get_or_create(session_id)
        session["interactions"].append({
            "question": question,
            "sql": sql,
            "result_summary": result_summary,
            "timestamp": time.time()
        })

        # Keep only last 10 interactions to avoid unbounded growth
        if len(session["interactions"]) > 10:
            session["interactions"] = session["interactions"][-10:]

        logger.debug(
            "Saved interaction to session",
            extra={
                "component": "unified_session",
                "session_id": (session_id or "none")[:8],
                "interaction_count": len(session["interactions"]),
                "event": "interaction_saved"
            }
        )

    @staticmethod
    def get_context_summary(session_id: str) -> Optional[str]:
        """
        Build a context summary from previous interactions for follow-up queries.

        Returns formatted text that can be prepended to the user message to provide
        conversation context for follow-up questions.

        Args:
            session_id: Unique session identifier

        Returns:
            Formatted context string, or None if no previous interactions
        """
        session = _session_state.get(session_id)
        if not session or not session.get("interactions"):
            return None

        interactions = session["interactions"]
        if not interactions:
            return None

        context_parts = ["## Previous Conversation Context\n"]
        for i, interaction in enumerate(interactions, 1):
            context_parts.append(f"**Q{i}**: {interaction['question']}")
            if interaction.get('sql'):
                context_parts.append(f"**SQL{i}**: ```{interaction['sql']}```")
            context_parts.append(f"**Result{i}**: {interaction['result_summary']}")
            context_parts.append("")

        return "\n".join(context_parts)

    @staticmethod
    def save_messages(session_id: str, messages: List[Dict[str, Any]]) -> None:
        """
        Store agent messages for conversation continuity.

        Args:
            session_id: Unique session identifier
            messages: List of message dicts from the Strands agent
        """
        session = SessionManager.get_or_create(session_id)
        session["messages"] = messages
        logger.debug(
            "Saved messages to session",
            extra={
                "component": "unified_session",
                "session_id": (session_id or "none")[:8],
                "message_count": len(messages),
                "event": "messages_saved"
            }
        )

    @staticmethod
    def get_messages(session_id: str) -> List[Dict[str, Any]]:
        """
        Retrieve stored agent messages for conversation continuity.

        Args:
            session_id: Unique session identifier

        Returns:
            List of message dicts, or empty list if no messages stored
        """
        session = _session_state.get(session_id)
        if not session:
            return []
        return session.get("messages", [])

    @staticmethod
    def clear_session(session_id: str) -> None:
        """Remove a session from the cache."""
        if session_id in _session_state:
            del _session_state[session_id]
            logger.info(
                "Cleared session",
                extra={
                    "component": "unified_session",
                    "session_id": (session_id or "none")[:8],
                    "event": "session_cleared"
                }
            )


def _cleanup_sessions() -> None:
    """
    LRU cleanup when session cache exceeds maximum size.
    Removes the oldest 20% of sessions.
    """
    if len(_session_state) <= _MAX_SESSION_CACHE_SIZE:
        return

    # Sort by last_accessed and remove oldest 20%
    sessions_by_time = sorted(
        _session_state.items(),
        key=lambda x: x[1].get("last_accessed", 0)
    )

    num_to_remove = len(_session_state) - int(_MAX_SESSION_CACHE_SIZE * 0.8)
    for session_id, _ in sessions_by_time[:num_to_remove]:
        del _session_state[session_id]

    logger.info(
        "Session LRU cleanup completed",
        extra={
            "component": "unified_session",
            "removed": num_to_remove,
            "remaining": len(_session_state),
            "event": "session_cleanup"
        }
    )
