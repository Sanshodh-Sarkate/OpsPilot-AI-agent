from cryptography.fernet import Fernet

from backend.core.config import settings


# Load Fernet cipher using the secret key from .env
def _get_cipher() -> Fernet:
    return Fernet(settings.ENCRYPTION_KEY.encode())


# Encrypt a sensitive string (like a DB URL) before saving to PostgreSQL
def encrypt_secret(plain_text: str) -> str:
    return _get_cipher().encrypt(plain_text.encode()).decode()


# Decrypt a stored secret when the backend needs to connect
def decrypt_secret(cipher_text: str) -> str:
    return _get_cipher().decrypt(cipher_text.encode()).decode()