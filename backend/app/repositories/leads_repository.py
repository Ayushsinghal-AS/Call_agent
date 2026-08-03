from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.lead import Lead
from app.utils.phone import normalize_phone_last10

_UPDATABLE_COLUMNS = [
    "full_name",
    "first_name",
    "email",
    "title",
    "company_name",
    "industry",
    "linkedin",
    "last_email_sent",
    "email_subject",
    "status",
    "sales_owner",
]


async def upsert_lead(session: AsyncSession, lead_fields: dict) -> Lead:
    """Insert a lead by phone_number, or update it if it already exists.
    Uses COALESCE so a payload with sparser dynamic_variables (e.g. a bare
    call_initiation_failure retry) can't blank out richer data captured
    earlier for the same lead."""
    stmt = insert(Lead).values(**lead_fields)
    update_set = {col: func.coalesce(stmt.excluded[col], getattr(Lead, col)) for col in _UPDATABLE_COLUMNS}
    stmt = stmt.on_conflict_do_update(
        index_elements=[Lead.phone_number],
        set_=update_set,
    ).returning(Lead)

    result = await session.execute(stmt)
    return result.scalar_one()


async def get_lead_by_phone(session: AsyncSession, phone_number: str) -> Lead | None:
    result = await session.execute(select(Lead).where(Lead.phone_number == phone_number))
    return result.scalar_one_or_none()


async def find_lead_for_inbound_call(session: AsyncSession, caller_id: str) -> Lead | None:
    last10 = normalize_phone_last10(caller_id)
    if not last10:
        return None
    result = await session.execute(select(Lead).where(Lead.phone_number.like(f"%{last10}")))
    return result.scalars().first()
