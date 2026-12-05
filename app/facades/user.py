from sqlalchemy.ext.asyncio import AsyncSession

from repositories import (
    AuditLogRepository,
    RoleRepository,
    UserRepository,
)

from schemas import (
    UserAdminUpdate,
    UserListResponse,
    UserRegistrationStatisticsResponse,
    UserResponse,
    UserSelfUpdate,
    UserStatisticsResponse,
)

from services import (
    AuditLogService,
    UserUpdateService,
)

from utils import (
    DataNormalizer,
    PasswordManager,
)


class UserFacade:
    """Coordinate user services, repositories, and audit logging."""

    def __init__(
        self,
        session: AsyncSession,
    ) -> None:
        """Initialize the user facade."""

        user_repository = UserRepository(session)
        role_repository = RoleRepository(session)
        audit_log_repository = AuditLogRepository(session)

        audit_log_service = AuditLogService(
            audit_log_repository=audit_log_repository,
        )

        normalizer = DataNormalizer()
        password_manager = PasswordManager()

        self.user_service = UserUpdateService(
            user_repository=user_repository,
            role_repository=role_repository,
            normalizer=normalizer,
            password_manager=password_manager,
        )

        self.user_service.audit_log_service = audit_log_service

    async def get_by_id(
        self,
        user_id: int,
    ) -> UserResponse:
        """Retrieve a user by their ID."""

        return await self.user_service.get_by_id(user_id)

    async def search(
        self,
        query: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> UserListResponse:
        """Search users with pagination."""

        return await self.user_service.search(
            query=query,
            page=page,
            page_size=page_size,
        )

    async def update_by_admin(
        self,
        admin_id: int,
        user_id: int,
        data: UserAdminUpdate,
    ) -> UserResponse:
        """Update a user's data using administrator privileges."""

        return await self.user_service.update_by_admin(
            admin_id=admin_id,
            user_id=user_id,
            data=data,
        )

    async def update_self(
        self,
        user_id: int,
        data: UserSelfUpdate,
    ) -> UserResponse:
        """Update the authenticated user's own profile."""

        return await self.user_service.update_self(
            user_id=user_id,
            data=data,
        )

    async def get_statistics(self) -> UserStatisticsResponse:
        """Retrieve aggregated user statistics."""

        return await self.user_service.get_statistics()

    async def get_registration_statistics(
        self,
        year: int | None = None,
    ) -> UserRegistrationStatisticsResponse:
        """Retrieve monthly user registration statistics."""

        return await self.user_service.get_registration_statistics(
            year=year,
        )