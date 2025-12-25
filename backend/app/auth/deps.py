from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from app.auth.jwt import decode_access_token
from app.db import db

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


async def get_current_user(token: str = Depends(oauth2_scheme)):
    payload = decode_access_token(token)

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(401, "Invalid token")

    row = await db.fetchrow(
        "SELECT * FROM users WHERE id=$1",
        int(user_id)
    )

    if not row:
        raise HTTPException(401, "User not found")

    if row["status"] != "active":
        raise HTTPException(403, "Account disabled")

    return dict(row)


# -------- PERMISSIONS --------

async def require_admin(user=Depends(get_current_user)):
    if user["role"] not in ("admin", "owner"):
        raise HTTPException(403, "Admin only")
    return user


async def require_owner(user=Depends(get_current_user)):
    if user["role"] != "owner":
        raise HTTPException(403, "Owner only")
    return user
