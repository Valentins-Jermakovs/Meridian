from fastapi import HTTPException

from models import AuditAction, User
from repositories import RoleRepository, UserRepository
from schemas.user import UserCreate, UserResponse
from services import AuditLogService
from utils import DataNormalizer, PasswordManager


class RegistrationService:
    """Handle user registration and default role assignment."""

    def __init__(
        self,
        user_repository: UserRepository,
        role_repository: RoleRepository,
        normalizer: DataNormalizer,
        password_manager: PasswordManager,
    ):
        """Initialize the registration service."""

        self.user_repository = user_repository
        self.role_repository = role_repository
        self.normalizer = normalizer
        self.password_manager = password_manager

        self.audit_log_service: AuditLogService | None = None

    async def _log_registration_event(
        self,
        user_id: int | None,
        description: str,
        success: bool = True,
    ) -> None:
        """Record a registration event."""

        if self.audit_log_service is not None:
            await self.audit_log_service.create(
                user_id=user_id,
                action=AuditAction.REGISTER,
                description=description,
                success=success,
            )

    async def register(
        self,
        data: UserCreate,
    ) -> UserResponse:
        """Register a new user and assign the default role."""

        try:
            username = self.normalizer.normalize_username(
                data.username
            )

            email = self.normalizer.normalize_email(
                str(data.email)
            )

            full_name = self.normalizer.normalize_text(
                data.full_name
            )

            existing_user = await self.user_repository.get_by_username(
                username
            )

            if existing_user is not None:
                await self._log_registration_event(
                    user_id=None,
                    description=f"Registration failed: username '{username}' already exists",
                    success=False,
                )

                raise HTTPException(
                    status_code=409,
                    detail="Username already exists",
                )

            existing_user = await self.user_repository.get_by_email(
                email
            )

            if existing_user is not None:
                await self._log_registration_event(
                    user_id=None,
                    description=f"Registration failed: email '{email}' already exists",
                    success=False,
                )

                raise HTTPException(
                    status_code=409,
                    detail="Email already exists",
                )

            role = await self.role_repository.get_by_name("user")

            if role is None:
                raise HTTPException(
                    status_code=500,
                    detail="Default role 'user' not found",
                )

            password_hash = self.password_manager.hash_password(
                data.password
            )

            user = User(
                username=username,
                full_name=full_name,
                email=email,
                password_hash=password_hash,
            )

            user = await self.user_repository.create(user)

            if user.id is None:
                raise HTTPException(
                    status_code=500,
                    detail="User ID was not generated",
                )

            if role.id is None:
                raise HTTPException(
                    status_code=500,
                    detail="Role ID was not generated",
                )

            await self.user_repository.add_role(
                user.id,
                role.id,
            )

            await self.user_repository.commit()

            roles = await self.user_repository.get_roles(user.id)

            await self._log_registration_event(
                user_id=user.id,
                description=f"User '{user.username}' successfully registered",
            )

            return UserResponse(
                id=user.id,
                username=user.username,
                full_name=user.full_name,
                email=user.email,
                roles=roles,
                is_active=user.is_active,
                created_at=user.created_at,
            )

        except HTTPException:
            raise

        except Exception:
            await self.user_repository.rollback()

            raise HTTPException(
                status_code=500,
                detail="Failed to register user",
            )