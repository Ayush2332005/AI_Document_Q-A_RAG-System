"""tests/unit/test_auth.py — Unit tests for security utilities."""
import pytest
from app.core.security import (
    hash_password, verify_password,
    create_access_token, decode_token, validate_token_type, TokenType,
)


def test_password_hash_and_verify():
    hashed = hash_password("MySecret1")
    assert verify_password("MySecret1", hashed)
    assert not verify_password("WrongPass1", hashed)


def test_password_hash_is_not_plaintext():
    hashed = hash_password("MySecret1")
    assert hashed != "MySecret1"


def test_access_token_roundtrip():
    token = create_access_token("user-uuid-123")
    payload = decode_token(token)
    assert payload["sub"] == "user-uuid-123"
    assert payload["type"] == "access"


def test_token_type_validation():
    token = create_access_token("user-uuid-123")
    payload = decode_token(token)
    assert validate_token_type(payload, TokenType.ACCESS)
    assert not validate_token_type(payload, TokenType.REFRESH)


def test_invalid_token_raises():
    from jose import JWTError
    with pytest.raises(JWTError):
        decode_token("not.a.valid.token")
