from fastapi import HTTPException
from app.db import db
from app.companies.models import (
    CompanyCreate,
    CompanyUpdate,
    KnowledgeItem,
    CompanyDetail,
)

# ============================================================
# COMPANY SERVICE
# ============================================================

class CompanyService:

    # --------------------------------------------------------
    # CREATE COMPANY
    # --------------------------------------------------------
    @staticmethod
    async def create_company(data: CompanyCreate):
        row = await db.fetchrow(
            """
            INSERT INTO companies (
                name, language, tone, system_prompt,
                calendly_url, plan,
                twilio_voice_number, twilio_whatsapp_number
            )
            VALUES ($1,$2,$3,$4,$5,$6,$7,$8)
            RETURNING *
            """,
            data.name,
            data.language,
            data.tone,
            data.system_prompt,
            data.calendly_url,
            data.plan,
            data.twilio_voice_number,
            data.twilio_whatsapp_number
        )

        return dict(row)

    # --------------------------------------------------------
    # LIST COMPANIES
    # --------------------------------------------------------
    @staticmethod
    async def list_companies():
        rows = await db.fetch(
            """
            SELECT *
            FROM companies
            ORDER BY created_at DESC
            """
        )
        return [dict(r) for r in rows]

    # --------------------------------------------------------
    # GET SINGLE COMPANY
    # --------------------------------------------------------
    @staticmethod
    async def get_company(company_id: int):
        row = await db.fetchrow(
            "SELECT * FROM companies WHERE id = $1",
            company_id
        )
        if not row:
            raise HTTPException(404, "Company not found")
        return dict(row)

    # --------------------------------------------------------
    # UPDATE COMPANY (PATCH / partial)
    # --------------------------------------------------------
    @staticmethod
    async def update_company(company_id: int, data: CompanyUpdate):
        """
        Effettua un update parziale prendendo solo i campi presenti.
        """
        existing = await db.fetchrow(
            "SELECT * FROM companies WHERE id = $1",
            company_id
        )
        if not existing:
            raise HTTPException(404, "Company not found")

        merged = {
            **dict(existing),
            **{k: v for k, v in data.dict().items() if v is not None}
        }

        row = await db.fetchrow(
            """
            UPDATE companies
            SET name=$1,
                language=$2,
                tone=$3,
                system_prompt=$4,
                calendly_url=$5,
                plan=$6,
                twilio_voice_number=$7,
                twilio_whatsapp_number=$8,
                updated_at=NOW()
            WHERE id=$9
            RETURNING *
            """,
            merged["name"],
            merged["language"],
            merged["tone"],
            merged["system_prompt"],
            merged["calendly_url"],
            merged["plan"],
            merged["twilio_voice_number"],
            merged["twilio_whatsapp_number"],
            company_id,
        )

        return dict(row)

    # --------------------------------------------------------
    # KNOWLEDGE BASE — LIST
    # --------------------------------------------------------
    @staticmethod
    async def get_knowledge_base(company_id: int):
        rows = await db.fetch(
            """
            SELECT key, value
            FROM company_knowledge
            WHERE company_id = $1
            ORDER BY key
            """,
            company_id
        )
        return [{"key": r["key"], "value": r["value"]} for r in rows]

    # --------------------------------------------------------
    # KNOWLEDGE BASE — REPLACE ALL ITEMS
    # --------------------------------------------------------
    @staticmethod
    async def update_knowledge_base(company_id: int, items: list[KnowledgeItem]):
        # remove previous
        await db.execute(
            "DELETE FROM company_knowledge WHERE company_id = $1",
            company_id
        )

        # insert new items
        for it in items:
            await db.execute(
                """
                INSERT INTO company_knowledge (company_id, key, value)
                VALUES ($1, $2, $3)
                """,
                company_id,
                it.key,
                it.value
            )

        return True

    # --------------------------------------------------------
    # USAGE STATS
    # --------------------------------------------------------
    @staticmethod
    async def get_usage_stats(company_id: int):
        calls_row = await db.fetchrow(
            """
            SELECT COUNT(*) AS total_calls,
                   COUNT(*) FILTER (WHERE sentiment = 'positive') AS positive_calls,
                   COUNT(*) FILTER (WHERE started_at >= date_trunc('month', NOW())) AS calls_this_month
            FROM calls
            WHERE company_id = $1
            """,
            company_id
        )

        sms_row = await db.fetchrow(
            """
            SELECT COUNT(*) AS sms_sent
            FROM calls
            WHERE company_id = $1 AND review_sms_sent = TRUE
            """,
            company_id
        )

        return {
            "total_calls": calls_row["total_calls"],
            "positive_calls": calls_row["positive_calls"],
            "calls_this_month": calls_row["calls_this_month"],
            "sms_sent": sms_row["sms_sent"],
        }

    # --------------------------------------------------------
    # FULL COMPANY DETAIL (used in frontend settings page)
    # --------------------------------------------------------
    @staticmethod
    async def get_full_company_detail(company_id: int) -> CompanyDetail:
        company = await CompanyService.get_company(company_id)
        kb = await CompanyService.get_knowledge_base(company_id)
        usage = await CompanyService.get_usage_stats(company_id)

        return CompanyDetail(
            company=company,
            knowledge_base=kb,
            usage=usage
        )
