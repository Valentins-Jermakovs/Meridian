import asyncio

from argon2 import PasswordHasher


class PasswordManager:
    """Handle password hashing and verification using Argon2."""

    def __init__(self):
        """Initialize the Argon2 password hasher."""

        self.hasher = PasswordHasher()

    def hash_password(
        self,
        password: str,
    ) -> str:
        """Hash a password using Argon2."""

        return self.hasher.hash(password)

    def _verify_password(
        self,
        password: str,
        password_hash: str,
    ) -> bool:
        """Verify a password against its Argon2 hash."""

        try:
            return self.hasher.verify(
                password_hash,
                password,
            )

        except Exception:
            return False

    async def verify_password(
        self,
        password: str,
        password_hash: str,
    ) -> bool:
        """Verify a password without blocking the event loop."""

        return await asyncio.to_thread(
            self._verify_password,
            password,
            password_hash,
        )