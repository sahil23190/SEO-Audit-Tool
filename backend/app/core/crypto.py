"""Symmetric encryption for OAuth tokens at rest (Google Search Console
refresh/access tokens -- see app/services/gsc_client.py). Fernet gives
authenticated encryption (HMAC-verified, tamper-evident) with zero new
dependencies: `cryptography` is already installed as a transitive dep of
python-jose[cryptography] (see requirements.txt).

Key rotation isn't implemented -- if TOKEN_ENCRYPTION_KEY is ever rotated,
every existing gsc_connections row becomes undecryptable and those users
need to reconnect. `cryptography.fernet.MultiFernet` (decrypt-tries-each-
key, encrypt-uses-the-first) is the standard fix if/when rotation is
needed; not built now since there's only ever been one key.
"""

from functools import lru_cache

from cryptography.fernet import Fernet

from app.core.config import get_settings


@lru_cache
def _get_fernet() -> Fernet:
    return Fernet(get_settings().token_encryption_key.encode())


def encrypt_token(plaintext: str) -> str:
    return _get_fernet().encrypt(plaintext.encode()).decode()


def decrypt_token(ciphertext: str) -> str:
    return _get_fernet().decrypt(ciphertext.encode()).decode()
