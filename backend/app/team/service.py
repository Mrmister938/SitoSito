import uuid
from fastapi import HTTPException
from app.db import db
from app.team.models import InviteCreate, AcceptInvite, TeamRole


class TeamService:

    # CREATE INVITE ----------------------------------------
    @staticmethod
    async def create_invite(company_id: int, data: InviteCreate):
        # Check if already invited or exists
        existing = await db.fetchrow("""
            SELECT * FROM team_members 
            WHERE company_id = $1 AND email = $2
        """, company_id, data.email)

        if existing:
            raise HTTPException(400, "User already invited or member")

        token = str(uuid.uuid4())

        row = await db.fetchrow("""
            INSERT INTO team_members (company_id, email, role, status, token)
            VALUES ($1, $2, $3, 'pending', $4)
            RETURNING id, email, role, status, token, created_at, last_login
        """, company_id, data.email, data.role, token)

        return dict(row)

    # LIST TEAM --------------------------------------------
    @staticmethod
    async def list_team(company_id: int):
        rows = await db.fetch("""
            SELECT tm.*, u.full_name
            FROM team_members tm
            LEFT JOIN users u ON tm.user_id = u.id
            WHERE tm.company_id = $1
            ORDER BY tm.created_at ASC
        """, company_id)

        return [dict(r) for r in rows]

    # ACCEPT INVITE ----------------------------------------
    @staticmethod
    async def accept_invite(data: AcceptInvite):
        invite = await db.fetchrow("""
            SELECT * FROM team_members WHERE token = $1 AND status = 'pending'
        """, data.token)

        if not invite:
            raise HTTPException(400, "Invalid or expired invite token")

        # Create user
        user = await db.fetchrow("""
            INSERT INTO users (email, full_name, password_hash)
            VALUES ($1, $2, crypt($3, gen_salt('bf')))
            RETURNING id
        """, invite["email"], data.full_name, data.password)

        # Update team_members → link user
        await db.execute("""
            UPDATE team_members
            SET user_id = $1, status = 'accepted'
            WHERE id = $2
        """, user["id"], invite["id"])

        return {"message": "Invite accepted"}

    # UPDATE ROLE ------------------------------------------
    @staticmethod
    async def update_role(member_id: int, role: TeamRole):
        row = await db.fetchrow("""
            UPDATE team_members
            SET role = $1
            WHERE id = $2
            RETURNING *
        """, role, member_id)

        if not row:
            raise HTTPException(404, "Member not found")

        return dict(row)

    # REMOVE MEMBER ----------------------------------------
    @staticmethod
    async def remove_member(member_id: int):
        await db.execute("DELETE FROM team_members WHERE id = $1", member_id)
        return {"removed": True}
