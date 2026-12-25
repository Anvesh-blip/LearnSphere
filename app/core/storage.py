
import os
from functools import lru_cache

from supabase import create_client

from dotenv import load_dotenv

load_dotenv()


BUCKET_NAME = "learnsphere-files"


def get_storage_backend() -> str:
    """Return the configured file storage backend."""
    backend = os.getenv("STORAGE_BACKEND", "local").lower()

    if backend not in {"local", "supabase"}:
        raise RuntimeError(
            "STORAGE_BACKEND must be either 'local' or 'supabase'"
        )

    return backend


@lru_cache(maxsize=1)
def get_supabase_client():
    """Create and cache the server-side Supabase client."""
    url = os.getenv("SUPABASE_URL")
    secret_key = os.getenv("SUPABASE_SECRET_KEY")

    if not url or not secret_key:
        raise RuntimeError(
            "SUPABASE_URL and SUPABASE_SECRET_KEY must be configured"
        )

    return create_client(url, secret_key)


def upload_file(storage_path: str, content: bytes, content_type: str):
    """Upload file bytes to the private Supabase bucket."""
    return get_supabase_client().storage.from_(BUCKET_NAME).upload(
        path=storage_path,
        file=content,
        file_options={
            "content-type": content_type,
            "upsert": "false",
        },
    )


def download_file(storage_path: str) -> bytes:
    """Download file bytes from the private Supabase bucket."""
    return get_supabase_client().storage.from_(BUCKET_NAME).download(
        storage_path
    )


def delete_file(storage_path: str):
    """Delete a file from the private Supabase bucket."""
    return get_supabase_client().storage.from_(BUCKET_NAME).remove(
        [storage_path]
    )
