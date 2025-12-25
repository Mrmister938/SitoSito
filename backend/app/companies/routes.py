from fastapi import APIRouter, Depends, HTTPException
from app.auth.deps import get_current_user
from app.companies.models import (
    CompanyCreate,
    CompanyUpdate,
    CompanyResponse,
    KnowledgeUpdatePayload,
    CompanyDetail,
)
from app.companies.service import CompanyService

router = APIRouter(prefix="/companies", tags=["Companies"])


# ============================================================
# CREATE COMPANY  (ADMIN ONLY)
# ============================================================
@router.post("/", response_model=CompanyResponse)
async def create_company(
    data: CompanyCreate,
    user=Depends(get_current_user)
):
    if user["role"] != "admin":
        raise HTTPException(403, "Only admins can create companies")

    return await CompanyService.create_company(data)


# ============================================================
# LIST COMPANIES  (ADMIN ONLY)
# ============================================================
@router.get("/", response_model=list[CompanyResponse])
async def list_companies(user=Depends(get_current_user)):
    if user["role"] != "admin":
        raise HTTPException(403, "Only admins can list all companies")

    return await CompanyService.list_companies()


# ============================================================
# GET COMPANY BASIC INFO
# ============================================================
@router.get("/{company_id}", response_model=CompanyResponse)
async def get_company(
    company_id: int,
    user=Depends(get_current_user),
):
    # Solo admin o membri della company
    if user["role"] != "admin" and user["company_id"] != company_id:
        raise HTTPException(403, "You cannot access other companies")

    return await CompanyService.get_company(company_id)


# ============================================================
# GET FULL COMPANY DETAIL (Settings Page)
# ============================================================
@router.get("/{company_id}/detail", response_model=CompanyDetail)
async def get_company_detail(
    company_id: int,
    user=Depends(get_current_user),
):
    if user["role"] != "admin" and user["company_id"] != company_id:
        raise HTTPException(403, "Not authorized")

    return await CompanyService.get_full_company_detail(company_id)


# ============================================================
# UPDATE COMPANY SETTINGS
# ============================================================
@router.put("/{company_id}", response_model=CompanyResponse)
async def update_company(
    company_id: int,
    data: CompanyUpdate,
    user=Depends(get_current_user)
):
    if user["role"] != "admin" and user["company_id"] != company_id:
        raise HTTPException(403, "Not authorized")

    return await CompanyService.update_company(company_id, data)


# ============================================================
# KNOWLEDGE BASE — LIST
# ============================================================
@router.get("/{company_id}/knowledge")
async def get_knowledge_base(
    company_id: int,
    user=Depends(get_current_user)
):
    if user["role"] != "admin" and user["company_id"] != company_id:
        raise HTTPException(403, "Not authorized")

    return await CompanyService.get_knowledge_base(company_id)


# ============================================================
# KNOWLEDGE BASE — UPDATE REPLACE ALL
# ============================================================
@router.put("/{company_id}/knowledge")
async def update_knowledge_base(
    company_id: int,
    payload: KnowledgeUpdatePayload,
    user=Depends(get_current_user)
):
    if user["role"] != "admin" and user["company_id"] != company_id:
        raise HTTPException(403, "Not authorized")

    await CompanyService.update_knowledge_base(company_id, payload.items)
    return {"success": True}
