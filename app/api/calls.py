from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.repositories.calls_repository import get_call_by_conversation_id, list_calls
from app.schemas.call import CallOut

router = APIRouter(prefix="/calls", tags=["calls"])


@router.get("", response_model=list[CallOut])
async def get_calls(
    limit: int = Query(50, le=200, ge=1),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    """Read-only endpoint mainly for verifying ingestion — lists the most
    recently stored calls, newest first."""
    calls = await list_calls(db, limit=limit, offset=offset)
    return [CallOut.model_validate(c) for c in calls]


@router.get("/{conversation_id}", response_model=CallOut)
async def get_call(conversation_id: str, db: AsyncSession = Depends(get_db)):
    call = await get_call_by_conversation_id(db, conversation_id)
    if call is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Call not found")
    return CallOut.model_validate(call)
