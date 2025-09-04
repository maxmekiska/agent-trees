import uuid
from typing import Optional
from agents.memory.session import SessionABC

from agent_trees.core.encrypt import EncryptedSession
from agent_trees.core.config import config  # Import singleton instance
from agent_trees.core.logger import internal_logger as logger
from agent_trees.core.agentictools import orchestrator_agent
from agents import (
    Runner,
    SQLiteSession,
    set_tracing_disabled,
)

set_tracing_disabled(disabled=True)

_sessions = {}


def create_session(session_id: Optional[str] = None) -> tuple[str, SessionABC]:
    """Create a new session or return existing session ID."""
    if session_id is None:
        session_id = str(uuid.uuid4())

    if config.use_distributed and config.postgres_url:
        from agents.extensions.memory.sqlalchemy_session import SQLAlchemySession

        underlying_session = SQLAlchemySession.from_url(
            session_id, url=config.postgres_url, create_tables=True
        )
    else:
        if session_id in _sessions:
            return session_id, _sessions[session_id]

        underlying_session = SQLiteSession(session_id)

    if config.encrypt_sessions:
        session = EncryptedSession(
            session_id=session_id,
            underlying_session=underlying_session,
            encryption_key=config.encryption_key,
            ttl=config.session_ttl,
        )
        logger.info("Created encrypted session: %s", session_id)
    else:
        session = underlying_session
        logger.info("Created plain session: %s", session_id)

    if not (config.use_distributed and config.postgres_url):
        _sessions[session_id] = session

    return session_id, session


async def process_message(
    message: str, session_id: Optional[str] = None
) -> tuple[str, str]:
    """
    Process a message and return (session_id, response).

    Args:
        message: User message to process
        session_id: Optional session ID for continuing conversation

    Returns:
        Tuple of (session_id, response)
    """
    session_id, session = create_session(session_id)

    try:
        logger.info(
            "[AGENT RUN] %s (model=%s) session=%s",
            orchestrator_agent.name,
            orchestrator_agent.model.model,
            session_id,
        )
        result = await Runner.run(orchestrator_agent, message, session=session)
        logger.info("[AGENT DONE] %s", orchestrator_agent.name)

        return session_id, result.final_output

    except Exception as e:
        logger.error("Error processing message: %s", e)
        return session_id, f"Error: {str(e)}"
