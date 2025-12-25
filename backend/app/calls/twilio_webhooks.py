from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import PlainTextResponse, HTMLResponse
from twilio.twiml.voice_response import VoiceResponse, Connect

from app.config import settings
from app.calls.service import create_call, complete_call
from app.calls.models import CallCreate
from app.db import db

router = APIRouter(prefix="/twilio", tags=["Twilio"])


# ==========================================================
# INCOMING CALL → DB RECORD + STREAM WEBSOCKET
# ==========================================================
@router.api_route("/incoming-call", methods=["POST", "GET"])
async def incoming_call(request: Request):
    form = await request.form()

    from_number = form.get("From")
    to_number = form.get("To")
    call_sid = form.get("CallSid")

    if not to_number:
        raise HTTPException(status_code=400, detail="Missing To number")

    # 1️⃣ IDENTIFICA L'AZIENDA DAL NUMERO TWILIO
    company_row = await db.fetchrow(
        """
        SELECT id 
        FROM companies 
        WHERE twilio_number = $1 OR whatsapp_number = $1
        """,
        to_number
    )

    if not company_row:
        resp = VoiceResponse()
        resp.say("Questo numero non è configurato.", language="it-IT")
        return HTMLResponse(str(resp))

    company_id = company_row["id"]

    # 2️⃣ CREA IL RECORD DELLA CHIAMATA
    call_data = CallCreate(
        company_id=company_id,
        from_number=from_number,
        to_number=to_number,
        twilio_call_sid=call_sid
    )

    call_id = await create_call(call_data)

    # 3️⃣ COSTRUISCI L'URL DELLO STREAM WEBSOCKET
    host = request.url.hostname or "localhost"

    # In locale Twilio non può chiamare ws://localhost → fallback
    if host in ["127.0.0.1", "localhost"]:
        ws_url = f"wss://{settings.PUBLIC_BASE_URL}/stream?call_id={call_id}&company_id={company_id}"
    else:
        ws_url = f"wss://{host}/stream?call_id={call_id}&company_id={company_id}"

    # 4️⃣ COSTRUISCI IL TWIML PER APRIRE LO STREAM
    response = VoiceResponse()
    connect = Connect()
    connect.stream(url=ws_url)
    response.append(connect)

    return HTMLResponse(str(response))


# ==========================================================
# TWILIO - CALL COMPLETED → POST-CALL PIPELINE
# ==========================================================
@router.post("/call-completed")
async def call_completed(request: Request):
    form = await request.form()

    call_sid = form.get("CallSid")
    recording_url = form.get("RecordingUrl")

    if not call_sid:
        return PlainTextResponse("Missing CallSid")

    row = await db.fetchrow(
        "SELECT id FROM calls WHERE twilio_call_sid = $1",
        call_sid
    )

    if not row:
        return PlainTextResponse("No call found")

    call_id = row["id"]

    # PIPELINE COMPLETA:
    # Deepgram → OpenAI → DB save
    await complete_call(call_id, recording_url)

    return PlainTextResponse("OK")


# ==========================================================
# TWILIO WHATSAPP (PLACEHOLDER)
# ==========================================================
@router.post("/incoming-whatsapp")
async def incoming_whatsapp(request: Request):
    form = await request.form()

    body = form.get("Body")
    from_number = form.get("From")
    to_number = form.get("To")

    # per ora ritorniamo semplicemente OK
    return PlainTextResponse("OK")
