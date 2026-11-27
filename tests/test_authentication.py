import pytest

from src.api.authentication import (
    AuthenticationError,
    issue_token,
    verify_token,
)


def test_token_round_trip_and_signature_validation():
    token = issue_token("benchmark-user", "test-secret", now=1000)

    user = verify_token(token, "test-secret", now=1100)

    assert user.subject == "benchmark-user"
    assert user.expires_at == 4600
    with pytest.raises(AuthenticationError, match="signature"):
        verify_token(token, "wrong-secret", now=1100)


def test_expired_token_is_rejected():
    token = issue_token("benchmark-user", "test-secret", now=1000)

    with pytest.raises(AuthenticationError, match="expired"):
        verify_token(token, "test-secret", now=4600)


def test_token_with_time_remaining_is_accepted():
    token = issue_token(
        "benchmark-user", "test-secret", expires_in_seconds=20, now=1000
    )

    assert verify_token(token, "test-secret", now=1000).subject == "benchmark-user"


def test_malformed_token_raises_authentication_error():
    with pytest.raises(AuthenticationError):
        verify_token("not-a-token", "test-secret", now=1000)
