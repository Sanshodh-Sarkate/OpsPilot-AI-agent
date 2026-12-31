import uuid

import pytest
from fastapi import HTTPException

from backend.core.encryption import decrypt_secret, encrypt_secret
from backend.core.rate_limit import enforce_rate_limit
from backend.core.security import (
    UserRole,
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


# Verify the /health endpoint returns 200 OK
def test_health_check(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


# Verify protected routes reject requests without a Bearer token
def test_auth_me_requires_token(client):
    res = client.get("/api/v1/auth/me")
    assert res.status_code in (401, 403)


# Verify Argon2 password hashing and verification
def test_password_hashing():
    hashed = hash_password("Secret@123")
    assert hashed != "Secret@123"
    assert verify_password("Secret@123", hashed) is True
    assert verify_password("WrongPass", hashed) is False


# Verify JWT creation and decoding
def test_jwt_roundtrip():
    token = create_access_token("user-1", UserRole.MANAGER.value, "org-1")
    payload = decode_access_token(token)
    assert payload["sub"] == "user-1"
    assert payload["role"] == "Manager"
    assert payload["org"] == "org-1"


# Verify Fernet encryption and decryption
def test_encryption_roundtrip():
    secret = "postgresql+psycopg://user:pass@localhost:5432/db"
    encrypted = encrypt_secret(secret)
    assert encrypted != secret
    assert decrypt_secret(encrypted) == secret


# Verify rate limiter blocks requests above the limit
def test_rate_limit_blocks_excess_requests():
    test_user = f"rate-test-{uuid.uuid4()}"
    for _ in range(3):
        enforce_rate_limit(test_user, max_requests=3, window_seconds=60)

    with pytest.raises(HTTPException) as exc:
        enforce_rate_limit(test_user, max_requests=3, window_seconds=60)
    assert exc.value.status_code == 429
