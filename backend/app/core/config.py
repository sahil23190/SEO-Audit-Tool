from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file="../.env", extra="ignore")

    environment: str = "development"
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    cors_origins: str = "http://localhost:3000"

    supabase_url: str = ""
    supabase_service_role_key: str = ""
    # HS256 secret used to verify Supabase-issued access tokens locally
    # (Dashboard -> Settings -> API -> JWT Settings) -- avoids a remote
    # auth.get_user() round-trip on every request.
    supabase_jwt_secret: str = ""

    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"

    google_pagespeed_api_key: str = ""

    redis_url: str = "redis://localhost:6379/0"

    # Optional: POSTed a JSON payload on audit completion/failure -- point
    # this at an n8n Webhook-trigger node URL to wire up automations.
    webhook_url: str = ""

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
