from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class UserRegistrationStatisticItem(BaseModel):
    month: int
    registrations: int


class UserRegistrationStatisticsResponse(BaseModel):
    year: int
    items: list[UserRegistrationStatisticItem]


class UserStatisticsResponse(BaseModel):
    total: int
    active: int
    blocked: int


class UserCreate(BaseModel):
    username: str = Field(
        min_length=5,
        max_length=100,
    )

    full_name: str = Field(
        min_length=10,
        max_length=255,
    )

    email: EmailStr

    password: str = Field(
        min_length=8,
        max_length=255,
    )


class UserSelfUpdate(BaseModel):
    username: str | None = Field(
        default=None,
        min_length=5,
        max_length=100,
    )

    full_name: str | None = Field(
        default=None,
        min_length=10,
        max_length=255,
    )

    email: EmailStr | None = None

    current_password: str | None = Field(
        default=None,
        min_length=1,
        max_length=255,
    )

    password: str | None = Field(
        default=None,
        min_length=8,
        max_length=255,
    )


class UserAdminUpdate(BaseModel):
    username: str | None = Field(
        default=None,
        min_length=5,
        max_length=100,
    )

    full_name: str | None = Field(
        default=None,
        min_length=10,
        max_length=255,
    )

    email: EmailStr | None = None

    password: str | None = Field(
        default=None,
        min_length=8,
        max_length=255,
    )

    is_active: bool | None = None
    roles: list[str] | None = None


class UserResponse(BaseModel):
    id: int
    username: str
    full_name: str
    email: EmailStr
    roles: list[str]
    is_active: bool
    created_at: datetime


class UserListItem(BaseModel):
    id: int
    username: str
    full_name: str
    email: EmailStr
    is_active: bool


class UserListResponse(BaseModel):
    items: list[UserListItem]
    page: int
    page_size: int
    total: int
    pages: int