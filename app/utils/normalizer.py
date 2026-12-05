class DataNormalizer:
    """Normalize user-provided text data."""

    def normalize_text(
        self,
        value: str,
    ) -> str:
        """Remove extra whitespace from text."""

        return " ".join(value.strip().split())

    def normalize_email(
        self,
        email: str,
    ) -> str:
        """Normalize an email address."""

        return email.strip().lower()

    def normalize_username(
        self,
        username: str,
    ) -> str:
        """Normalize a username."""

        return username.strip().lower()