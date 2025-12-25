from datetime import datetime
from pydantic import BaseModel, EmailStr
from typing import Optional, Literal

# Ruoli possibili nel team
TeamRole = Literal["owner", "admin", "member"]

# Stato invito
InviteStatus = Literal["pending", "accepted"]


# --------------------------
# MODEL: CREATE INVITE
# --------------------------
class InviteCreate(BaseModel):
    email: EmailStr
    role: TeamRole = "member"


# --------------------------
# MODEL: INVITE RESPONSE
# --------------------------
class InviteResponse(BaseModel):
    id: int
    email: EmailStr
    role: TeamRole
    status: InviteStatus
    token: str
    created_at: datetime


# --------------------------
# MODEL: TEAM MEMBER RESPONSE
# --------------------------
class TeamMember(BaseModel):
    id: int
    user_id: int
    email: EmailStr
    full_name: Optional[str]
    role: TeamRole
    status: InviteStatus
    last_login: Optional[datetime]
    created_at: datetime


# --------------------------
# MODEL: ACCEPT INVITE
# --------------------------
class AcceptInvite(BaseModel):
    token: str
    password: str
    full_name: str
