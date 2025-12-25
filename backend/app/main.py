from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.auth.routes import router as auth_router
from app.companies.routes import router as companies_router
from app.calls.routes import router as calls_router
from app.calls.stream import router as stream_router
from app.calls.twilio_webhooks import router as twilio_router
from app.team.routes import router as team_router
from app.users.routes import router as users_router
from app.tasks.routes import router as tasks_router

from app.config import settings
from app.db import db


app = FastAPI(
    title="AVIX AI Backend",
    version="1.0.0"
)

# =====================================
# CORS (Next.js)
# =====================================
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],    # In produzione → ["https://tuodominio.com"]
    allow_methods=["*"],
    allow_headers=["*"],
    allow_credentials=True,
)

# =====================================
# DB Startup / Shutdown
# =====================================
@app.on_event("startup")
async def startup():
    await db.connect()

@app.on_event("shutdown")
async def shutdown():
    await db.disconnect()

# =====================================
# ROUTERS
# =====================================
app.include_router(auth_router,     prefix="/auth",     tags=["Auth"])
app.include_router(users_router,    prefix="/users",    tags=["Users"])
app.include_router(team_router,     prefix="/team",     tags=["Team"])
app.include_router(companies_router, prefix="/companies", tags=["Companies"])

# Calls + Twilio streaming
app.include_router(calls_router,     prefix="/calls",   tags=["Calls"])
app.include_router(stream_router,    prefix="/calls",   tags=["Streaming"])
app.include_router(twilio_router,    prefix="/twilio",  tags=["Twilio"])

# Tasks (cleanup recordings)
app.include_router(tasks_router, prefix="/tasks", tags=["Tasks"])

# =====================================
# ROOT
# =====================================
@app.get("/")
async def root():
    return {
        "status": "ok",
        "app": "AVIX AI Backend",
        "environment": settings.ENVIRONMENT,
    }
