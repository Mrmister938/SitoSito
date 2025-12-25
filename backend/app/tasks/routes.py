from fastapi import APIRouter, Depends, HTTPException
from app.tasks.cleanup_recordings import cleanup_old_recordings
from app.config import settings

router = APIRouter(prefix="/tasks", tags=["Tasks"])


def verify_admin_key(api_key: str | None):
    if settings.ADMIN_API_KEY and api_key != settings.ADMIN_API_KEY:
        raise HTTPException(status_code=401, detail="Invalid admin API key")


@router.post("/cleanup")
async def run_cleanup(x_api_key: str = None):
    """
    Esegue manualmente la pulizia dei file audio vecchi.
    """
    verify_admin_key(x_api_key)

    await cleanup_old_recordings()

    return {"status": "ok", "message": "Cleanup eseguito correttamente"}
