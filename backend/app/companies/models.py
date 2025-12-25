from datetime import datetime
from pydantic import BaseModel, Field
from typing import Optional, List, Literal, Dict


# ============================================================
# ENUM TYPES
# ============================================================

LanguageType = Literal["it", "en", "es", "fr", "de"]
ToneType = Literal["professional", "friendly", "concise", "energetic"]
PlanType = Literal["free", "starter", "pro", "enterprise"]


# ============================================================
# BASE COMPANY MODEL
# ============================================================

class CompanyBase(BaseModel):
    name: str = Field(..., description="Company name")
    language: LanguageType = "it"
    tone: ToneType = "professional"

    # Phone numbers used for voice and WhatsApp routing
    twilio_voice_number: Optional[str] = None
    twilio_whatsapp_number: Optional[str] = None

    # Optional scheduling link (Calendly, Cal.com, etc.)
    calendly_url: Optional[str] = None

    # System prompt personalization for the AI assistant
    system_prompt: Optional[str] = Field(
        None,
        description="Custom system prompt for the AI receptionist"
    )

    # Billing plan for the SaaS
    plan: PlanType = "starter"

    class Config:
        orm_mode = True
        from_attributes = True


# ============================================================
# OUTPUT MODEL
# ============================================================

class CompanyResponse(CompanyBase):
    id: int
    created_at: datetime
    updated_at: datetime


# ============================================================
# CREATION PAYLOAD
# ============================================================

class CompanyCreate(CompanyBase):
    pass


# ============================================================
# UPDATE PAYLOAD
# ============================================================

class CompanyUpdate(BaseModel):
    name: Optional[str] = None
    language: Optional[LanguageType] = None
    tone: Optional[ToneType] = None
    system_prompt: Optional[str] = None
    calendly_url: Optional[str] = None
    plan: Optional[PlanType] = None
    twilio_voice_number: Optional[str] = None
    twilio_whatsapp_number: Optional[str] = None

    class Config:
        orm_mode = True
        from_attributes = True


# ============================================================
# KNOWLEDGE BASE ITEMS
# ============================================================

class KnowledgeItem(BaseModel):
    key: str
    value: str


class KnowledgeUpdatePayload(BaseModel):
    items: List[KnowledgeItem]


# ============================================================
# FULL DETAIL RESPONSE (Company + KB + Usage Stats)
# ============================================================

class CompanyDetail(BaseModel):
    company: CompanyResponse
    knowledge_base: List[KnowledgeItem]
    usage: Dict[str, int]  # Example: {"calls_this_month": 41, "sms_sent": 12}

    class Config:
        orm_mode = True
        from_attributes = True
