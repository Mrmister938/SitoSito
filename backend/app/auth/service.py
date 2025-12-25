import uuid
from fastapi import HTTPException
from app.db import db
from app.auth.hashing import hash_password, verify_password
from app.auth.jwt import create_access_token, create_refresh_token
from app.auth.models import (
    UserCreate,
    UserInviteCreate,
    UserAcceptInvite,
    UserLogin
)


class UserService:

    # ============================================================
    # REGISTER NEW USER  (admin only)
    # ============================================================
    @staticmethod
    async def create_user(data: UserCreate):
        existing = await db.fetchrow(
            "SELECT id FROM users WHERE email=$1",
            data.email
        )
        if existing:
            raise HTTPException(400, "Email already registered")

        hashed = hash_password(data.password)

        row = await db.fetchrow(
            """
            INSERT INTO users (email, full_name, password_hash, company_id, role, status)
            VALUES ($1,$2,$3,$4,$5,'active')
            RETURNING id, company_id, email, full_name, role, status, last_login
            """,
            data.email,
            data.full_name,
            hashed,
            data.company_id,
            data.role,
        )

        return dict(row)

    # ============================================================
    # INVITE USER
    # ============================================================
    @staticmethod
    async def invite_user(company_id: int, inviter_id: int, data: UserInviteCreate):
        existing = await db.fetchrow(
            "SELECT id FROM users WHERE email=$1",
            data.email
        )
        if existing:
            raise HTTPException(400, "Email already registered")

        token = uuid.uuid4().hex

        row = await db.fetchrow(
            """
            INSERT INTO users (email, full_name, company_id, role, status, invite_token, invited_by)
            VALUES ($1,$2,$3,$4,'invited',$5,$6)
            RETURNING id, email, full_name, company_id, role, status, invite_token
            """,
            data.email,
            data.full_name,
            company_id,
            data.role,
            token,
            inviter_id
        )

        return dict(row)

    # ============================================================
    # ACCEPT INVITE
    # ============================================================
    @staticmethod
    async def accept_invite(data: UserAcceptInvite):
        row = await db.fetchrow(
            "SELECT * FROM users WHERE invite_token=$1 AND status='invited'",
            data.invite_token
        )

        if not row:
            raise HTTPException(400, "Invalid or expired invite token")

        hashed = hash_password(data.password)

        new_user = await db.fetchrow(
            """
            UPDATE users
            SET password_hash=$1,
                status='active',
                invite_token=NULL,
                updated_at=NOW()
            WHERE id=$2
            RETURNING id, company_id, email, full_name, role, status, last_login
            """,
            hashed,
            row["id"]
        )

        return dict(new_user)

    # ============================================================
    # LOGIN
    # ============================================================
    @staticmethod
    async def login(data: UserLogin):
        user = await db.fetchrow(
            "SELECT * FROM users WHERE email=$1",
            data.email
        )

        if not user:
            raise HTTPException(404, "User not found")

        if user["status"] != "active":
            raise HTTPException(403, "Account not active")

        if not verify_password(data.password, user["password_hash"]):
            raise HTTPException(401, "Invalid credentials")

        # Update last login
        await db.execute(
            "UPDATE users SET last_login=NOW() WHERE id=$1",
            user["id"]
        )

        payload = {
            "sub": str(user["id"]),
            "company_id": user["company_id"],
            "role": user["role"]
        }

        return {
            "access_token": create_access_token(payload),
            "refresh_token": create_refresh_token(payload),
            "user": {
                "id": user["id"],
                "company_id": user["company_id"],
                "email": user["email"],
                "full_name": user["full_name"],
                "role": user["role"],
                "status": user["status"],
                "last_login": user["last_login"],
            }
        }


# ============================================================
# REFRESH SESSION
# ============================================================
async def refresh_user_session(user_id: int):
    """
    Genera nuovi token partendo dal refresh token.
    """
    # Recuperiamo i dati dell’utente
    user = await db.fetchrow(
        "SELECT id, company_id, role FROM users WHERE id=$1",
        user_id
    )

    if not user:
        raise HTTPException(404, "User not found")

    payload = {
        "sub": str(user["id"]),
        "company_id": user["company_id"],
        "role": user["role"]
    }

    return {
        "access_token": create_access_token(payload),
        "refresh_token": create_refresh_token(payload),
    }
