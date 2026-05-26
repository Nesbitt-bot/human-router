"""Application settings loaded from environment variables."""

from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings."""

    # Database
    postgres_user: str = "hrp_user"
    postgres_password: str = "hrp_dev_password"
    postgres_db: str = "human_response_platform"
    postgres_host: str = "postgres"
    postgres_port: int = 5432

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    # Redis
    redis_host: str = "redis"
    redis_port: int = 6379
    redis_db: int = 0

    @property
    def redis_url(self) -> str:
        return f"redis://{self.redis_host}:{self.redis_port}/{self.redis_db}"

    # Server
    api_host: str = "0.0.0.0"
    api_host_port: int = 8000
    web_host_port: int = 3000

    # Security
    jwt_secret: str = "change_this_in_production"
    api_key_salt: str = "change_this_in_production"

    # Token pricing (micros per token)
    token_input_price_micros: int = 10
    token_output_price_micros: int = 20

    # Placeholder behavior
    placeholder_initial_delay: int = 0
    placeholder_waiting_delay: int = 300
    placeholder_claimed_delay: int = 60
    placeholder_interval: int = 3600
    placeholder_max_count: int = 24

    # Request defaults
    request_default_expires_in: int = 86400
    claim_timeout: int = 600

    # Object storage
    object_storage_root: str = "./storage"

    # Logging
    log_level: str = "INFO"

    # Debug
    debug: bool = False

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
