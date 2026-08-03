from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.batch import Batch


async def create_batch(session: AsyncSession, batch_fields: dict) -> Batch:
    batch = Batch(**batch_fields)
    session.add(batch)
    await session.flush()
    return batch


async def get_batch_by_batch_call_id(session: AsyncSession, batch_call_id: str) -> Batch | None:
    result = await session.execute(select(Batch).where(Batch.batch_call_id == batch_call_id))
    return result.scalar_one_or_none()


async def get_or_create_placeholder_batch(session: AsyncSession, batch_call_id: str) -> Batch:
    """A webhook can arrive referencing a batch_call_id we never recorded
    ourselves (e.g. a batch triggered manually outside this app, or historical
    backfill data). Rather than dropping the FK link, create a bare-bones
    batch row so the call can still be associated with it."""
    existing = await get_batch_by_batch_call_id(session, batch_call_id)
    if existing:
        return existing

    stmt = (
        insert(Batch)
        .values(batch_call_id=batch_call_id)
        .on_conflict_do_nothing(index_elements=[Batch.batch_call_id])
        .returning(Batch)
    )
    result = await session.execute(stmt)
    batch = result.scalar_one_or_none()
    if batch is not None:
        return batch

    # Lost the race to another concurrent webhook — fetch what it inserted.
    return await get_batch_by_batch_call_id(session, batch_call_id)
