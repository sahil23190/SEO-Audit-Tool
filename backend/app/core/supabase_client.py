from functools import lru_cache

from supabase import Client, ClientOptions, create_client

from app.core.config import get_settings

# The SDK's own default (120s) is far too generous for a client called
# dozens of times per job (every status update, every section write) --
# a single degraded call could eat most of a job's time budget before our
# own job_timeout / analysis-phase safety net ever gets a chance to react.
# 20s is still generous for what's normally a sub-second REST call.
_POSTGREST_TIMEOUT = 20


@lru_cache
def get_supabase_admin() -> Client:
    """Service-role client. Bypasses RLS -- used by API routes and workers
    that need to write on behalf of the system (e.g. the audit pipeline)."""
    settings = get_settings()
    return create_client(
        settings.supabase_url,
        settings.supabase_service_role_key,
        options=ClientOptions(postgrest_client_timeout=_POSTGREST_TIMEOUT),
    )
