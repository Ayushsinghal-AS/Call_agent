from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.logging import get_logger
from app.repositories.batches_repository import get_batch_by_batch_call_id
from app.schemas.batch import BatchOut, BatchUploadResponse
from app.services.batch_service import process_batch_upload

router = APIRouter(prefix="/batches", tags=["batches"])
logger = get_logger(__name__)


@router.post("/upload", response_model=BatchUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_batch(
    file: UploadFile = File(..., description="Lead list as .xlsx or .csv"),
    call_name: str = Form(..., description="Campaign name shown in the ElevenLabs dashboard"),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    """Uploads a lead list and places an outbound batch call via ElevenLabs.
    Every lead is upserted into `leads` first; set DRY_RUN_BATCH_CALLS=true
    in .env to exercise this endpoint without spending real calling credits.
    """
    if not file.filename or not file.filename.lower().endswith((".xlsx", ".xls", ".csv")):
        raise HTTPException(status_code=400, detail="Only .xlsx, .xls, or .csv files are accepted")

    file_bytes = await file.read()

    try:
        result = await process_batch_upload(db, file_bytes, file.filename, call_name, settings)
    except ValueError as exc:
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except Exception as exc:
        await db.rollback()
        logger.exception("Unexpected error while processing batch upload")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to process batch upload"
        ) from exc

    return BatchUploadResponse(
        batch=BatchOut.model_validate(result["batch"]),
        leads_upserted=result["leads_upserted"],
        dry_run=result["dry_run"],
    )


@router.get("/{batch_call_id}", response_model=BatchOut)
async def get_batch(batch_call_id: str, db: AsyncSession = Depends(get_db)):
    batch = await get_batch_by_batch_call_id(db, batch_call_id)
    if batch is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Batch not found")
    return BatchOut.model_validate(batch)
