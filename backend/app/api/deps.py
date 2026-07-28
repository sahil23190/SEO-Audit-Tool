from supabase import Client

from app.core.supabase_client import get_supabase_admin


def get_db() -> Client:
    return get_supabase_admin()
