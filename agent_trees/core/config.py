import os
from typing import Optional
from dataclasses import dataclass, field


@dataclass
class Config:
    """Application configuration with environment variable support."""

    api_key: str = field(default_factory=lambda: os.getenv("KEY", ""))
    base_url: str = field(
        default_factory=lambda: os.getenv("BASE_URL", "https://openrouter.ai/api/v1")
    )
    tavily_api_key: str = field(default_factory=lambda: os.getenv("TAVILY_API_KEY", ""))

    use_distributed: bool = field(
        default_factory=lambda: os.getenv("USE_DISTRIBUTED", "false").lower() == "true"
    )
    postgres_url: str = field(default_factory=lambda: os.getenv("DATABASE_URL", ""))

    encrypt_sessions: bool = field(
        default_factory=lambda: os.getenv("ENCRYPT_SESSIONS", "true").lower() == "true"
    )
    encryption_key: Optional[str] = field(
        default_factory=lambda: os.getenv("ENCRYPTION_KEY")
    )
    session_ttl: int = field(
        default_factory=lambda: int(os.getenv("SESSION_TTL", "600"))
    )

    orchestrator_model: str = field(
        default_factory=lambda: os.getenv(
            "ORCHESTRATOR_MODEL", "anthropic/claude-3.5-sonnet"
        )
    )
    spanish_model: str = field(
        default_factory=lambda: os.getenv("SPANISH_MODEL", "openai/gpt-4o-mini")
    )
    french_model: str = field(
        default_factory=lambda: os.getenv("FRENCH_MODEL", "openai/gpt-4o-mini")
    )
    travel_model: str = field(
        default_factory=lambda: os.getenv(
            "TRAVEL_MODEL", "meta-llama/llama-3.1-8b-instruct"
        )
    )
    italian_model: str = field(
        default_factory=lambda: os.getenv("ITALIAN_MODEL", "openai/gpt-4o-mini")
    )

    log_level: str = field(default_factory=lambda: os.getenv("LOG_LEVEL", "INFO"))

    def __post_init__(self):
        """Validate configuration on initialization."""
        if self.encrypt_sessions and not self.encryption_key:
            raise ValueError("ENCRYPTION_KEY required when ENCRYPT_SESSIONS=true")
        if self.use_distributed and not self.postgres_url:
            raise ValueError("DATABASE_URL required when USE_DISTRIBUTED=true")


config = Config()
