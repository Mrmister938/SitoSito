from fastapi import APIRouter, Depends, HTTPException
from app.users.models import UserResponse, UserUpdate, UserMeUpdate
from app.users.service import UserService
from app.auth.deps import get_current_user

router = APIRouter(prefix="/users", tags=["Users"])


# ================================
# GET ME
# ================================
@router.get("/me", response_model=UserResponse)
async def get_me(user=Depends(get_current_user)):
    return user


# ================================
# UPDATE ME
# ================================
@router.put("/me", response_model=UserResponse)
async def update_me(data: UserMeUpdate, user=Depends(get_current_user)):
    updated = await UserService.update_me(user["id"], data)
    return updated


# ================================
# GET USER BY ID
# ================================
@router.get("/{user_id}", response_model=UserResponse)
async def get_user(user_id: int, user=Depends(get_current_user)):
    # (opzionale) limitazione per multitenancy
    return await UserService.get_user(user_id)


# ================================
# LIST USERS IN COMPANY
# ================================
@router.get("/company/{company_id}", response_model=list[UserResponse])
async def list_company_users(company_id: int, user=Depends(get_current_user)):
    return await UserService.list_company_users(company_id)


# ================================
# UPDATE USER (ADMIN)
# ================================
@router.put("/{user_id}", response_model=UserResponse)
async def update_user(user_id: int, data: UserUpdate, user=Depends(get_current_user)):
    # qui in futuro metteremo i controlli dei ruoli
    return await UserService.update_user(user_id, data)


# ================================
# DELETE USER
# ================================
@router.delete("/{user_id}")
async def delete_user(user_id: int, user=Depends(get_current_user)):
    await UserService.delete_user(user_id)
    return {"deleted": True}
