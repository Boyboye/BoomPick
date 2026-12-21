"""Select repository implementation from environment settings."""

from ..config import Settings
from .base import Repository
from .in_memory import InMemoryRepository
from .sqlite_repo import SQLiteRepository
from .supabase_repo import SupabaseRepository


def create_repository(settings: Settings) -> Repository:
    choice = settings.repository_backend.lower().strip()
    if choice == "memory":
        return InMemoryRepository()
    if choice == "sqlite":
        return SQLiteRepository(settings.database_path)
    if choice == "supabase":
        if not settings.supabase_url or not settings.supabase_service_key:
            raise RuntimeError("SUPABASE_URL and SUPABASE_SERVICE_KEY are required for supabase repository")
        return SupabaseRepository(settings.supabase_url, settings.supabase_service_key)
    # auto: prefer supabase when configured, else sqlite
    if settings.supabase_url and settings.supabase_service_key:
        return SupabaseRepository(settings.supabase_url, settings.supabase_service_key)
    return SQLiteRepository(settings.database_path)
