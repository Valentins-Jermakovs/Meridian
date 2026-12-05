from sqlalchemy.ext.asyncio import AsyncSession

from sqlmodel import select

from models import Role


class RoleRepository:
    """Handle role database operations."""

    def __init__(
        self,
        session: AsyncSession,
    ):
        """Initialize the repository."""

        self.session = session

    async def get_by_name(
        self,
        name: str,
    ) -> Role | None:
        """Retrieve a role by its name."""

        result = await self.session.execute(
            select(Role).where(
                Role.name == name
            )
        )

        row = result.first()

        return row[0] if row is not None else None

    async def get_by_names(
        self,
        names: list[str],
    ) -> list[Role]:
        """Retrieve roles by their names."""

        result = await self.session.execute(
            select(Role).where(
                Role.name.in_(names)
            )
        )

        return [row[0] for row in result.all()]