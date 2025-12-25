import json
from datetime import datetime
from typing import Optional, Dict, Any, List

import httpx
from fastapi import HTTPException

from app.db import db
from app.config import settings
from app.calls.models import (
    CallCreate,
    CallUpdate,
    CallResponse,
    CallStatus
)

from openai import OpenAI
from supabase import create_client, Client

openai_client = OpenAI(api_key=settings.OPENAI_API_KEY)

# Init Supabase client
supabase: Client = create_client(settings.SUPABASE_URL, settings.SUPABASE_KEY)

# ==========================================================
# CREATE CALL
# ==========================================================
async def create_call(data: CallCreate) -> int:
    """
    Crea un record della chiamata nel database.
    """
    row = await db.fetchrow(
        """
        INSERT INTO calls (
            company_id, from_number, to_number, twilio_call_sid,
            status, started_at
        )
        VALUES ($1, $2, $3, $4, 'ringing', NOW())
        RETURNING id
        """,
        data.company_id,
        data.from_number,
        data.to_number,
        data.twilio_call_sid
    )

    if not row:
        raise HTTPException(500, "Could not create call")

    return row["id"]


# ==========================================================
# UPDATE STATUS
# ==========================================================
async def update_status(call_id: int, status: CallStatus):
    await db.execute(
        "UPDATE calls SET status = $1 WHERE id = $2",
        status,
        call_id
    )


# ==========================================================
# DOWNLOAD TWILIO AUDIO + UPLOAD TO SUPABASE
# ==========================================================
async def save_recording_to_supabase(twilio_url: str, call_id: int) -> Optional[str]:
    """
    Scarica il file da Twilio e lo carica su Supabase Storage.
    Ritorna recording_path (non URL firmato).
    """

    if not twilio_url:
        return None

    try:
        async with httpx.AsyncClient(timeout=60) as client:
            audio = await client.get(twilio_url + ".mp3")  # Force mp3
            audio.raise_for_status()
            content = audio.content

        file_path = f"recordings/{call_id}/{datetime.utcnow().isoformat()}.mp3"

        supabase.storage.from_("recordings").upload(
            file_path,
            content,
            file_options={"content-type": "audio/mpeg"}
        )

        return file_path

    except Exception as e:
        print("SUPABASE UPLOAD ERROR:", e)
        return None


# ==========================================================
# DEEPGRAM TRANSCRIPTION
# ==========================================================
async def transcribe_with_deepgram(recording_url: str) -> str:
    """
    Usa Deepgram per trascrivere l'audio registrato da Twilio.
    """
    if not settings.DEEPGRAM_API_KEY:
        return ""

    payload = {
        "url": recording_url,
        "smart_format": True,
        "punctuate": True,
        "language": "it"
    }

    try:
        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.post(
                "https://api.deepgram.com/v1/listen",
                headers={
                    "Authorization": f"Token {settings.DEEPGRAM_API_KEY}",
                    "Content-Type": "application/json",
                },
                json=payload
            )

        resp.raise_for_status()
        dg = resp.json()

        transcript = (
            dg.get("results", {})
            .get("channels", [{}])[0]
            .get("alternatives", [{}])[0]
            .get("transcript", "")
        )

        return transcript or ""

    except Exception as e:
        print("DEEPGRAM ERROR:", e)
        return ""


# ==========================================================
# OPENAI POST-CALL ANALYSIS
# ==========================================================
async def analyze_with_openai(transcript: str, company_name: str) -> Dict[str, Any]:
    """
    Analisi AI della chiamata (sentiment, topic, intent, etc.).
    """
    prompt = f"""
Analizza la seguente conversazione telefonica per l'azienda {company_name}.

TRASCRIZIONE:
{transcript}

RITORNA SOLO JSON VALIDO con:
{{
  "summary": "...",
  "sentiment": "positive | neutral | negative",
  "sentiment_score": 0-1,
  "topic": "...",
  "customer_intent": "...",
  "needs_followup": true/false
}}
"""

    try:
        completion = openai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "Restituisci solo JSON valido."},
                {"role": "user", "content": prompt}
            ]
        )

        raw = completion.choices[0].message.content
        return json.loads(raw)

    except Exception:
        return {
            "summary": transcript[:300],
            "sentiment": "neutral",
            "sentiment_score": 0.5,
            "topic": "",
            "customer_intent": "",
            "needs_followup": False,
        }


# ==========================================================
# COMPLETE CALL PIPELINE
# ==========================================================
async def complete_call_pipeline(call_id: int, company_id: int, twilio_recording_url: Optional[str]):
    """
    Pipeline completa eseguita dal webhook Twilio:
    - scarica audio
    - salva su Supabase
    - trascrivi
    - analizza
    - aggiorna database
    """

    # 1️⃣ Carica il file su Supabase
    recording_path = None
    if twilio_recording_url:
        recording_path = await save_recording_to_supabase(twilio_recording_url, call_id)

    # 2️⃣ Trascrizione
    transcript = ""
    if twilio_recording_url:
        transcript = await transcribe_with_deepgram(twilio_recording_url)

    # 3️⃣ Analisi AI
    row = await db.fetchrow("SELECT name FROM companies WHERE id = $1", company_id)
    company_name = row["name"] if row else "Azienda"

    analysis = await analyze_with_openai(transcript, company_name)

    # 4️⃣ Salva nel database
    await db.execute(
        """
        UPDATE calls
        SET 
            status = 'completed',
            ended_at = NOW(),
            recording_path = $1,
            transcript = $2,
            analysis_summary = $3,
            analysis_json = $4,
            sentiment = $5,
            sentiment_score = $6,
            topic = $7,
            customer_intent = $8
        WHERE id = $9
        """,
        recording_path,
        transcript,
        analysis.get("summary"),
        json.dumps(analysis),
        analysis.get("sentiment"),
        analysis.get("sentiment_score"),
        analysis.get("topic"),
        analysis.get("customer_intent"),
        call_id
    )

    return True


# ==========================================================
# QUERIES
# ==========================================================
async def get_calls_by_company(company_id: int) -> List[Dict[str, Any]]:
    rows = await db.fetch(
        """
        SELECT *
        FROM calls
        WHERE company_id = $1
        ORDER BY started_at DESC
        """,
        company_id
    )
    return [dict(r) for r in rows]


async def get_active_calls(company_id: int):
    rows = await db.fetch(
        """
        SELECT *
        FROM calls
        WHERE company_id = $1 AND status = 'in_progress'
        ORDER BY started_at DESC
        """,
        company_id
    )
    return [dict(r) for r in rows]
