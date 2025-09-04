import logging
import os
from typing import Optional


def setup_logging(
    name: str = "agent_trees", level: Optional[str] = None
) -> logging.Logger:
    """
    Configure logging once for the entire application.

    Args:
        name: Logger name to create
        level: Logging level (defaults to LOG_LEVEL env var or INFO)

    Returns:
        Configured logger instance
    """
    level = level or os.getenv("LOG_LEVEL", "INFO")

    if not logging.getLogger().handlers:
        logging.basicConfig(
            level=getattr(logging, level.upper()),
            format="[%(levelname)s] %(asctime)s %(name)s - %(message)s",
        )
        logging.getLogger("httpx").setLevel(logging.WARNING)

    return logging.getLogger(name)


internal_logger = setup_logging("agent_trees.internal")

api_logger = setup_logging("agent_trees.api")
