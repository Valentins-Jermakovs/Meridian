from datetime import datetime, timedelta, timezone

import jwt


class JWTManager:
    """Create, decode, and validate JWT access tokens."""

    def __init__(
        self,
        secret_key: str,
        algorithm: str,
        access_token_expire_minutes: int,
    ):
        """Initialize the JWT manager."""

        self.secret_key = secret_key
        self.algorithm = algorithm
        self.access_token_expire_minutes = access_token_expire_minutes

    def create_access_token(
        self,
        user_id: int,
        roles: list[str],
    ) -> str:
        """Create a signed JWT access token."""

        now = datetime.now(timezone.utc)

        payload = {
            "sub": str(user_id),
            "roles": roles,
            "type": "access",
            "iat": now,
            "exp": now + timedelta(
                minutes=self.access_token_expire_minutes
            ),
        }

        return jwt.encode(
            payload,
            self.secret_key,
            algorithm=self.algorithm,
        )

    def decode_access_token(
        self,
        token: str,
    ) -> dict:
        """Decode and verify a JWT access token."""

        return jwt.decode(
            token,
            self.secret_key,
            algorithms=[self.algorithm],
        )

    def validate_access_token(
        self,
        token: str,
    ) -> dict:
        """Validate the access token payload."""

        payload = self.decode_access_token(token)

        if payload.get("type") != "access":
            raise jwt.InvalidTokenError("Invalid token type")

        if not payload.get("sub"):
            raise jwt.InvalidTokenError("Missing subject")

        return payload

    def has_role(
        self,
        token: str,
        role: str,
    ) -> bool:
        """Check whether the token contains a specific role."""

        payload = self.validate_access_token(token)

        return role in payload.get("roles", [])

    def get_user_id(
        self,
        token: str,
    ) -> int:
        """Extract the user ID from an access token."""

        payload = self.validate_access_token(token)

        return int(payload["sub"])

    def get_roles(
        self,
        token: str,
    ) -> list[str]:
        """Extract user roles from an access token."""

        payload = self.validate_access_token(token)

        return payload.get("roles", [])