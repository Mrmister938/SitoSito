from datetime import datetime
from pydantic import BaseModel
from typing import Optional, Literal, List, Dict, Any


# ===========================
# ENUMS
# ===========================
CallStatus = Literal[
    "ringing",
    "in_progress",
    "completed",
    "failed"
]

SentimentType = Literal["positive", "neutral", "negative"]


# ===========================
# INPUT MODELS
# ===========================
class CallCreate(BaseModel):
    company_id: int
    from_number: str
    to_number: str
    twilio_call_sid: Optional[str] = None


class CallUpdate(BaseModel):
    status: Optional[CallStatus] = None
    recording_path: Optional[str] = None     # path interno Supabase
    transcript: Optional[str] = None
    analysis_summary: Optional[str] = None
    analysis_json: Optional[Dict[str, Any]] = None


# ===========================
# RESPONSE MODELS
# ===========================
class CallResponse(BaseModel):
    id: int
    company_id: int
    from_number: str
    to_number: str
    status: CallStatus
    started_at: datetime
    ended_at: Optional[datetime]

    # Dashboard fields
    duration_seconds: Optional[int] = None

    sentiment: Optional[SentimentType] = None
    sentiment_score: Optional[float] = None
    topic: Optional[str] = None
    customer_intent: Optional[str] = None

    # Post-call analysis
    recording_path: Optional[str] = None      # path storage
    transcript: Optional[str] = None
    analysis_summary: Optional[str] = None
    analysis_json: Optional[Dict[str, Any]] = None

    # CTA (SMS recensione)
    review_sms_sent: Optional[bool] = None

    class Config:
        orm_mode = True
        from_attributes = True
        json_encoders = {
            datetime: lambda v: v.isoformat() if v else None
        }


# ===========================
# LIST WRAPPER
# ===========================
class CallListResponse(BaseModel):
    calls: List[CallResponse]
