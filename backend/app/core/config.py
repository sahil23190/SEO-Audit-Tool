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

    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"

    google_pagespeed_api_key: str = ""

    redis_url: str = "redis://localhost:6379/0"

    # Optional: POSTed a JSON payload on audit completion/failure -- point
    # this at an n8n Webhook-trigger node URL to wire up automations.
    webhook_url: str = ""

    # ---- Keyword Research (Google Search Console) ----
    # Fernet key encrypting GSC OAuth tokens at rest -- generate with:
    #   python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
    token_encryption_key: str = ""
    # Signs the short-lived OAuth `state` JWT (any long random string) --
    # separate from token_encryption_key since they serve different
    # purposes (signing vs. encryption); don't reuse key material.
    oauth_state_secret: str = ""
    google_oauth_client_id: str = ""
    google_oauth_client_secret: str = ""
    # Must exactly match an authorized redirect URI configured on the
    # Google Cloud OAuth client, e.g. http://localhost:8001/gsc/callback
    google_oauth_redirect_uri: str = ""
    # Where /gsc/callback redirects the browser back to after connecting.
    frontend_url: str = "http://localhost:3000"
    # Real search-volume data for arbitrary keywords (not scoped to any
    # one user's site) via Bing Webmaster Tools' GetKeywordStats API --
    # one backend-held key, same pattern as google_pagespeed_api_key.
    # Settings -> API Access in https://www.bing.com/webmasters (requires
    # one verified site on that account, then works for any keyword).
    bing_webmaster_api_key: str = ""

    # Base URL of a self-hosted wrapper around Google Trends' "related
    # queries" data (see app/services/trends_related.py). NOT an official
    # Google API -- it scrapes trends.google.com and can be rate-limited by
    # Google unpredictably. Blank disables trends-based related-keyword
    # suggestions; GSC-derived related keywords still work without it.
    trends_api_base_url: str = ""

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
