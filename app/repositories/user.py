from sqlalchemy.ext.asyncio import AsyncSession

from sqlmodel import delete, func, or_, select

from models import Role, User, UserRole


class UserRepository:
    """Handle user database operations."""

    def __init__(
        self,
        session: AsyncSession,
    ):
        """Initialize the repository."""

        self.session = session

    async def commit(self):
        """Commit pending database changes."""

        await self.session.commit()

    async def rollback(self):
        """Rollback pending database changes."""

        await self.session.rollback()

    async def search(
        self,
        query: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[User], int]:
        """Search users with pagination."""

        filters = []

        if query:
            search_query = f"%{query.strip()}%"

            filters.append(
                or_(
                    User.username.ilike(search_query),
                    User.full_name.ilike(search_query),
                    User.email.ilike(search_query),
                )
            )

        count_result = await self.session.execute(
            select(func.count(User.id)).where(*filters)
        )
        total = count_result.one()[0]

        statement = (
            select(User)
            .where(*filters)
            .order_by(User.id)
            .offset((page - 1) * page_size)
            .limit(page_size)
        )

        result = await self.session.execute(statement)

        users = [row[0] for row in result.all()]

        return users, total

    async def _get_user(self, *conditions) -> User | None:
        """Retrieve a user using the specified conditions."""

        result = await self.session.execute(
            select(User).where(*conditions)
        )

        row = result.one_or_none()

        return row[0] if row is not None else None

    async def get_by_id(
        self,
        user_id: int,
    ) -> User | None:
        """Retrieve a user by ID."""

        return await self._get_user(
            User.id == user_id
        )

    async def get_by_login(
        self,
        login: str,
    ) -> User | None:
        """Retrieve a user by username or email."""

        return await self._get_user(
            or_(
                User.username == login,
                User.email == login,
            )
        )

    async def get_by_email(
        self,
        email: str,
    ) -> User | None:
        """Retrieve a user by email."""

        return await self._get_user(
            User.email == email
        )

    async def get_by_username(
        self,
        username: str,
    ) -> User | None:
        """Retrieve a user by username."""

        return await self._get_user(
            User.username == username
        )

    async def get_roles(
        self,
        user_id: int,
    ) -> list[str]:
        """Retrieve the role names assigned to a user."""

        result = await self.session.execute(
            select(Role.name)
            .join(
                UserRole,
                Role.id == UserRole.role_id,
            )
            .where(
                UserRole.user_id == user_id
            )
        )

        return [row[0] for row in result.all()]

    async def create(
        self,
        user: User,
    ) -> User:
        """Create a user."""

        self.session.add(user)

        await self.session.flush()
        await self.session.refresh(user)

        return user

    async def update(
        self,
        user: User,
    ) -> User:
        """Update an existing user."""

        self.session.add(user)

        await self.session.flush()
        await self.session.refresh(user)

        return user

    async def add_role(
        self,
        user_id: int,
        role_id: int,
    ) -> UserRole:
        """Assign a role to a user."""

        user_role = UserRole(
            user_id=user_id,
            role_id=role_id,
        )

        self.session.add(user_role)

        await self.session.flush()

        return user_role

    async def set_roles(
        self,
        user_id: int,
        role_ids: list[int],
    ) -> None:
        """Replace the roles assigned to a user."""

        await self.session.execute(
            delete(UserRole).where(
                UserRole.user_id == user_id
            )
        )

        self.session.add_all(
            [
                UserRole(
                    user_id=user_id,
                    role_id=role_id,
                )
                for role_id in role_ids
            ]
        )

        await self.session.flush()

    async def get_statistics(
        self,
    ) -> dict[str, int]:
        """Retrieve aggregated user statistics."""

        statement = select(
            func.count(User.id),
            func.count(User.id).filter(
                User.is_active.is_(True)
            ),
            func.count(User.id).filter(
                User.is_active.is_(False)
            ),
        )

        result = await self.session.execute(statement)

        total, active, blocked = result.one()

        return {
            "total": total,
            "active": active,
            "blocked": blocked,
        }

    async def get_registration_statistics(
        self,
        year: int,
    ) -> list[dict[str, int | str]]:
        """Retrieve monthly registration statistics."""

        month_expression = func.extract(
            "month",
            User.created_at,
        )

        year_expression = func.extract(
            "year",
            User.created_at,
        )

        statement = (
            select(
                month_expression.label("month"),
                func.count(User.id).label("registrations"),
            )
            .where(year_expression == year)
            .group_by(month_expression)
            .order_by(month_expression)
        )

        result = await self.session.execute(statement)

        registrations_by_month = {
            int(row.month): int(row.registrations)
            for row in result.all()
        }

        return [
            {
                "month": month,
                "registrations": registrations_by_month.get(month, 0),
            }
            for month in range(1, 13)
        ]