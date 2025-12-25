from fastapi import APIRouter, Depends, HTTPException, Response, Request
from app.auth.models import UserRegister, UserLogin, TokenResponse
from app.auth.service import register_user, login_user, refresh_user_session
from app.auth.jwt import decode_refresh_token
from app.auth.deps import get_current_user

router = APIRouter(prefix="/auth", tags=["Auth"])


# ============================
# REGISTER
# ============================
@router.post("/register")
async def register_user_route(data: UserRegister):
    return await register_user(data)


# ============================
# LOGIN (SET COOKIES)
# ============================
@router.post("/login")
async def login_route(data: UserLogin, response: Response):
    tokens = await login_user(data)

    # Imposta cookie httpOnly
    response.set_cookie(
        key="access_token",
        value=tokens["access_token"],
        httponly=True,
        secure=True,
        samesite="lax",
        path="/",
    )
    response.set_cookie(
        key="refresh_token",
        value=tokens["refresh_token"],
        httponly=True,
        secure=True,
        samesite="lax",
        path="/",
    )

    return {"status": "ok"}


# ============================
# LOGOUT
# ============================
@router.post("/logout")
async def logout_route(response: Response):
    response.delete_cookie("access_token")
    response.delete_cookie("refresh_token")
    return {"status": "logged_out"}


# ============================
# ME (user info)
# ============================
@router.get("/me")
async def me_route(user=Depends(get_current_user)):
    return user


# ============================
# REFRESH (READ COOKIE)
# ============================
@router.post("/refresh")
async def refresh_route(request: Request, response: Response):
    refresh_token = request.cookies.get("refresh_token")
    if not refresh_token:
        raise HTTPException(401, "Missing refresh token")

    payload = decode_refresh_token(refresh_token)
    if not payload:
        raise HTTPException(401, "Invalid refresh token")

    new_tokens = await refresh_user_session(payload["sub"])

    # aggiorna cookies
    response.set_cookie(
        key="access_token",
        value=new_tokens["access_token"],
        httponly=True,
        secure=True,
        samesite="lax",
        path="/",
    )
    response.set_cookie(
        key="refresh_token",
        value=new_tokens["refresh_token"],
        httponly=True,
        secure=True,
        samesite="lax",
        path="/",
    )

    return {"status": "refreshed"}
