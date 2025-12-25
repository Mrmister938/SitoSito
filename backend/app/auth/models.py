from pydantic import BaseModel, EmailStr
from typing import Optional, Literal
from datetime import datetime

RoleType = Literal["owner", "admin", "member"]
StatusType = Literal["active", "invited", "disabled"]

class UserBase(BaseModel):
    email: EmailStr
    full_name: str
    role: RoleType = "member"
    status: StatusType = "active"


class UserCreate(BaseModel):
    email: EmailStr
    full_name: str
    password: str
    company_id: int
    role: RoleType = "member"


class UserInviteCreate(BaseModel):
    email: EmailStr
    full_name: str
    role: RoleType = "member"


class UserAcceptInvite(BaseModel):
    invite_token: str
    password: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: int
    company_id: int
    email: EmailStr
    full_name: str
    role: RoleType
    status: StatusType
    last_login: Optional[datetime]

    class Config:
        orm_mode = True


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    user: UserResponse
