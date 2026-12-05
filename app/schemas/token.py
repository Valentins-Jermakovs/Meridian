from pydantic import BaseModel


class TokenCleanupResponse(BaseModel):
    expired_deleted: int
    revoked_deleted: int