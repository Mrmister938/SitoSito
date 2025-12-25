from fastapi import APIRouter, Depends
from app.team.models import InviteCreate, AcceptInvite
from app.team.service import TeamService
from app.auth.deps import get_current_user

router = APIRouter(prefix="/team", tags=["Team"])


# INVITARE UN MEMBRO
@router.post("/invite")
async def invite_member(
    data: InviteCreate,
    user=Depends(get_current_user)
):
    company_id = user["company_id"]
    return await TeamService.create_invite(company_id, data)


# LISTA DEI MEMBRI DEL TEAM
@router.get("/")
async def list_team(
    user=Depends(get_current_user)
):
    company_id = user["company_id"]
    return await TeamService.list_team(company_id)


# ACCETTARE INVITO
@router.post("/accept")
async def accept_invite(data: AcceptInvite):
    return await TeamService.accept_invite(data)


# CAMBIARE RUOLO
@router.put("/{member_id}/role/{new_role}")
async def change_role(
    member_id: int,
    new_role: str,
    user=Depends(get_current_user)
):
    return await TeamService.update_role(member_id, new_role)


# RIMUOVERE MEMBRO
@router.delete("/{member_id}")
async def delete_member(
    member_id: int,
    user=Depends(get_current_user)
):
    return await TeamService.remove_member(member_id)
