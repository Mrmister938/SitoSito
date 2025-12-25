from datetime import datetime, timedelta
from fastapi import APIRouter
from app.db import db

router = APIRouter()

RETENTION_DAYS = 30


@router.post("/cleanup")
async def cleanup_old_recordings():
    """
    Cancella recording_url più vecchi di X giorni
    lasciando però transcript e analisi intatti.
    """
    threshold = datetime.utcnow() - timedelta(days=RETENTION_DAYS)

    result = await db.execute(
        """
        UPDATE calls
        SET recording_url = NULL
        WHERE recording_url IS NOT NULL
        AND started_at < $1
        """,
        threshold
    )

    return {
        "status": "ok",
        "message": f"Recording URLs older than {RETENTION_DAYS} days removed.",
        "rows_updated": result
    }
