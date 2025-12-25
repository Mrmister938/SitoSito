from datetime import datetime
from pydantic import BaseModel, EmailStr
from typing import Optional, Literal

# Ruoli disponibili
UserRole = Literal["owner", "admin", "member"]

# Stato account
UserStatus = Literal["active", "disabled", "pending"]


class UserBase(BaseModel):
    email: EmailStr
    full_name: str
    role: UserRole = "member"
    status: UserStatus = "active"


class UserResponse(UserBase):
    id: int
    company_id: Optional[int]
    created_at: datetime
    last_login: Optional[datetime]

    class Config:
        orm_mode = True
        from_attributes = True


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    password: Optional[str] = None
    role: Optional[UserRole] = None
    status: Optional[UserStatus] = None


class UserMeUpdate(BaseModel):
    full_name: Optional[str] = None
    password: Optional[str] = None
