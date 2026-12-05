import hashlib
import secrets


class RefreshTokenManager:
    """Generate, hash, and verify refresh tokens."""

    def generate_token(self) -> str:
        """Generate a cryptographically secure refresh token."""

        return secrets.token_urlsafe(64)

    def hash_token(
        self,
        token: str,
    ) -> str:
        """Generate a SHA-256 hash of a refresh token."""

        return hashlib.sha256(
            token.encode("utf-8")
        ).hexdigest()

    def verify_token(
        self,
        token: str,
        token_hash: str,
    ) -> bool:
        """Verify a refresh token using constant-time comparison."""

        return secrets.compare_digest(
            self.hash_token(token),
            token_hash,
        )