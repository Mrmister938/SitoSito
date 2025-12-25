from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import PlainTextResponse, JSONResponse

from app.calls.models import CallCreate
from app.calls.service import (
    create_call,
    update_status,
    complete_call_pipeline,
    get_calls_by_company,
    get_active_calls
)
from app.auth.deps import get_current_user
from app.db import db

router = APIRouter(prefix="/calls", tags=["Calls"])


# ==========================================================
# CREATE NEW CALL  (chiamato SOLO da Twilio webhook)
# ==========================================================
@router.post("/create")
async def create_new_call(data: CallCreate):
    """
    Crea un record della chiamata quando Twilio colpisce /incoming-call.
    """
    call_id = await create_call(data)
    return {"call_id": call_id, "status": "ringing"}


# ==========================================================
# UPDATE CALL STATUS (manual override)
# ==========================================================
@router.post("/{call_id}/status")
async def update_call_status(call_id: int, body: dict):
    """
    Aggiorna lo stato della chiamata (ringing → in_progress, ecc.).
    """
    status = body.get("status")
    if not status:
        raise HTTPException(400, "Missing status")
    await update_status(call_id, status)
    return {"call_id": call_id, "updated_status": status}


# ==========================================================
# LIST CALLS OF A COMPANY
# ==========================================================
@router.get("/company/{company_id}")
async def list_company_calls(
    company_id: int,
    user=Depends(get_current_user)
):
    # TODO: check che l'user appartenga alla company
    calls = await get_calls_by_company(company_id)
    return {"calls": calls}


# ==========================================================
# ACTIVE CALLS (real-time dashboard)
# ==========================================================
@router.get("/company/{company_id}/active")
async def list_active_calls(
    company_id: int,
    user=Depends(get_current_user)
):
    calls = await get_active_calls(company_id)
    return {"active_calls": calls}


# ==========================================================
# TWILIO → CALL COMPLETED WEBHOOK
# Here Twilio sends:
# - RecordingUrl
# - CallSid
# - etc.
# ==========================================================
@router.post("/twilio/completed")
async def twilio_completed(request: Request):
    form = await request.form()

    call_sid = form.get("CallSid")
    recording_url = form.get("RecordingUrl")

    if not call_sid:
        raise HTTPException(400, "Missing CallSid")

    # Trova il record della chiamata
    row = await db.fetchrow(
        "SELECT id, company_id FROM calls WHERE twilio_call_sid = $1",
        call_sid
    )

    if not row:
        return PlainTextResponse("No record", status_code=200)

    call_id = row["id"]
    company_id = row["company_id"]

    # Esegue tutta la pipeline:
    # 1) salva recording su Supabase
    # 2) trascrive via Deepgram
    # 3) analizza via OpenAI
    # 4) aggiorna DB
    # 5) eventualmente manda SMS recensione
    await complete_call_pipeline(
        call_id=call_id,
        company_id=company_id,
        twilio_recording_url=recording_url
    )

    return PlainTextResponse("OK")


# ==========================================================
# GET CALL DETAIL (debugment only)
# ==========================================================
@router.get("/{call_id}")
async def get_call_detail(call_id: int, user=Depends(get_current_user)):
    row = await db.fetchrow("SELECT * FROM calls WHERE id = $1", call_id)
    if not row:
        raise HTTPException(404, "Call not found")
    return dict(row)
