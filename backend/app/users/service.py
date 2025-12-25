from fastapi import HTTPException
from app.db import db
from app.auth.hashing import hash_password
from app.users.models import UserUpdate, UserMeUpdate


class UserService:
    
    # ================================
    # GET USER BY ID
    # ================================
    @staticmethod
    async def get_user(user_id: int):
        row = await db.fetchrow(
            "SELECT * FROM users WHERE id=$1",
            user_id
        )
        if not row:
            raise HTTPException(404, "User not found")
        return dict(row)

    # ================================
    # GET ALL USERS IN COMPANY
    # ================================
    @staticmethod
    async def list_company_users(company_id: int):
        rows = await db.fetch(
            """
            SELECT id, email, full_name, role, status, created_at, last_login
            FROM users
            WHERE company_id=$1
            ORDER BY created_at ASC
            """,
            company_id
        )
        return [dict(r) for r in rows]

    # ================================
    # UPDATE USER (ADMIN USE)
    # ================================
    @staticmethod
    async def update_user(user_id: int, data: UserUpdate):
        existing = await db.fetchrow(
            "SELECT * FROM users WHERE id=$1",
            user_id
        )
        if not existing:
            raise HTTPException(404, "User not found")

        hashed_pw = hash_password(data.password) if data.password else existing["password_hash"]

        row = await db.fetchrow(
            """
            UPDATE users
            SET full_name = COALESCE($1, full_name),
                role = COALESCE($2, role),
                status = COALESCE($3, status),
                password_hash = $4
            WHERE id=$5
            RETURNING id, email, full_name, role, status, company_id, created_at, last_login
            """,
            data.full_name,
            data.role,
            data.status,
            hashed_pw,
            user_id
        )

        return dict(row)

    # ================================
    # UPDATE SELF (non admin)
    # ================================
    @staticmethod
    async def update_me(user_id: int, data: UserMeUpdate):
        row = await db.fetchrow(
            "SELECT * FROM users WHERE id=$1",
            user_id
        )
        if not row:
            raise HTTPException(404, "User not found")

        hashed_pw = hash_password(data.password) if data.password else row["password_hash"]

        updated = await db.fetchrow(
            """
            UPDATE users
            SET full_name = COALESCE($1, full_name),
                password_hash = $2
            WHERE id=$3
            RETURNING id, email, full_name, role, status, company_id, created_at, last_login
            """,
            data.full_name,
            hashed_pw,
            user_id
        )
        return dict(updated)

    # ================================
    # DELETE USER
    # ================================
    @staticmethod
    async def delete_user(user_id: int):
        row = await db.fetchrow(
            "SELECT id FROM users WHERE id=$1",
            user_id
        )
        if not row:
            raise HTTPException(404, "User not found")

        await db.execute("DELETE FROM users WHERE id=$1", user_id)
        return True
