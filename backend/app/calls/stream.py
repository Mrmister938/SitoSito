import json
import asyncio
from datetime import datetime

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from app.db import db
from app.config import settings

import websockets

router = APIRouter()


# ==========================================================
# Helper: build system prompt personalizzato per tenant
# ==========================================================
async def build_system_prompt(company_id: int) -> str:
    row = await db.fetchrow(
        "SELECT name, system_prompt FROM companies WHERE id = $1",
        company_id
    )

    if not row:
        return "Sei un assistente vocale aziendale."

    return row["system_prompt"] or f"Sei il receptionist virtuale dell'azienda {row['name']}."


# ==========================================================
# MAIN STREAM HANDLER
# ==========================================================
@router.websocket("/stream")
async def stream_handler(ws: WebSocket):
    await ws.accept()

    # Query params
    params = dict(ws.query_params)
    call_id = params.get("call_id")
    company_id = params.get("company_id")

    if not call_id or not company_id:
        await ws.close()
        return

    try:
        call_id = int(call_id)
        company_id = int(company_id)
    except:
        await ws.close()
        return

    print(f"🔌 Stream connected | call_id={call_id} company_id={company_id}")

    # Aggiorna stato chiamata
    await db.execute(
        "UPDATE calls SET status='in_progress' WHERE id=$1",
        call_id
    )

    # Prompt personalizzato
    system_prompt = await build_system_prompt(company_id)

    # ==========================================================
    # CONNESSIONE OPENAI REALTIME
    # ==========================================================
    try:
        openai_ws = await websockets.connect(
            "wss://api.openai.com/v1/realtime?model=gpt-4o-realtime-preview",
            extra_headers={
                "Authorization": f"Bearer {settings.OPENAI_API_KEY}",
                "OpenAI-Beta": "realtime=v1",
            }
        )
    except Exception as e:
        print("❌ Cannot connect to OpenAI RealTime:", e)
        await ws.close()
        return

    # Configurazione sessione
    session_config = {
        "type": "session.update",
        "session": {
            "voice": "alloy",
            "instructions": system_prompt,
            "turn_detection": {"type": "server_vad"},
            "modalities": ["text", "audio"],
            "temperature": 0.4,
            "input_audio_format": "g711_ulaw",
            "output_audio_format": "g711_ulaw",
        }
    }

    await openai_ws.send(json.dumps(session_config))

    # Messaggio iniziale: GENERA AUDIO
    await openai_ws.send(json.dumps({
        "type": "response.create",
        "response": {
            "instructions": "Ciao, sono l'assistente. Come posso aiutarti?"
        }
    }))

    # ==========================================================
    # TASK: TWILIO → OPENAI
    # ==========================================================
    async def twilio_to_openai():
        async for text in ws.iter_text():
            try:
                data = json.loads(text)
            except:
                continue

            event = data.get("event")

            if event == "start":
                print("🎙️ Twilio stream started")

            elif event == "media":
                ulaw = data["media"]["payload"]
                await openai_ws.send(json.dumps({
                    "type": "input_audio_buffer.append",
                    "audio": ulaw
                }))

            elif event == "stop":
                print("🛑 Twilio stopped streaming audio")
                await openai_ws.send(json.dumps({
                    "type": "input_audio_buffer.commit"
                }))

    # ==========================================================
    # TASK: OPENAI → TWILIO
    # ==========================================================
    async def openai_to_twilio():
        async for raw_msg in openai_ws:
            try:
                msg = json.loads(raw_msg)
            except:
                continue

            msg_type = msg.get("type")

            # Audio in uscita
            if msg_type == "response.audio.delta":
                delta = msg.get("delta")
                if delta:
                    await ws.send_json({
                        "event": "media",
                        "media": {"payload": delta}
                    })

            # Testo per logs
            elif msg_type == "response.output_text.delta":
                print("📝 AI:", msg.get("delta"))

    # ==========================================================
    # Esecuzione bidirezionale
    # ==========================================================
    try:
        await asyncio.gather(
            twilio_to_openai(),
            openai_to_twilio()
        )
    except WebSocketDisconnect:
        print("🔌 WebSocket client disconnected")
    except Exception as e:
        print("❌ Stream error:", e)
    finally:
        await openai_ws.close()
        await ws.close()

        await db.execute(
            "UPDATE calls SET status='completed', ended_at=NOW() WHERE id=$1",
            call_id
        )

        print(f"🔚 Stream closed | call_id={call_id}")
