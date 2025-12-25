# app/storage/service.py
import datetime
from app.storage.supabase import supabase_storage
from app.db import db

BUCKET = "recordings"


# ----------------------------
# SALVA REGISTRAZIONE
# ----------------------------
async def save_call_recording(call_id: int, audio_bytes: bytes) -> str:
    """
    Salva la registrazione audio su Supabase Storage.
    Path: recordings/{call_id}/{YYYYMMDD-HHMMSS}.wav
    """
    timestamp = datetime.datetime.utcnow().strftime("%Y%m%d-%H%M%S")
    file_path = f"{call_id}/{timestamp}.wav"

    supabase_storage.upload_file(
        BUCKET,
        file_path,
        audio_bytes
    )

    storage_path = f"{call_id}/{timestamp}.wav"

    # aggiorna DB
    await db.execute(
        "UPDATE calls SET recording_path = $1 WHERE id = $2",
        storage_path,
        call_id
    )

    return storage_path


# ----------------------------
# URL FIRMATO (DOWNLOAD)
# ----------------------------
async def get_recording_signed_url(call_id: int) -> str:
    row = await db.fetchrow(
        "SELECT recording_path FROM calls WHERE id = $1",
        call_id
    )

    if not row or not row["recording_path"]:
        return None

    return supabase_storage.get_signed_url(BUCKET, row["recording_path"])


# ----------------------------
# DELETE OLD RECORDINGS (30 giorni)
# ----------------------------
async def delete_old_recordings():
    """
    Cancella in Supabase tutte le registrazioni più vecchie di 30 giorni.
    """
    rows = await db.fetch("""
        SELECT id, recording_path, started_at
        FROM calls
        WHERE recording_path IS NOT NULL
          AND started_at < NOW() - INTERVAL '30 days'
    """)

    for r in rows:
        path = r["recording_path"]
        supabase_storage.delete_file(BUCKET, path)

        await db.execute(
            "UPDATE calls SET recording_path = NULL WHERE id = $1",
            r["id"]
        )

    return len(rows)
