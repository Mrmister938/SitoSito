from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError

from app.auth.jwt import decode_access_token
from app.auth.service import UserService
from app.db import db

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


async def get_db():
    """
    Restituisce una connessione attiva al database.
    """
    if db.pool is None:
        raise HTTPException(status_code=500, detail="Database not connected")
    return db


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    database=Depends(get_db)
):
    """
    Decodifica il token JWT e restituisce l'utente autenticato.
    """
    try:
        payload = decode_access_token(token)
        user_id: int = payload.get("sub")

        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication token",
            )

        user = await UserService(database).get_user_by_id(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found",
            )

        return user

    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )
