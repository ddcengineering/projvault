import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from projvault.database import get_db
from projvault.models.drawing import Drawing
from projvault.schemas.drawing import DrawingCreate, DrawingListResponse, DrawingResponse

router = APIRouter(prefix="/drawings", tags=["drawings"])


@router.get("/{drawing_id}", response_model=DrawingResponse)
async def get_drawing(drawing_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Drawing).where(Drawing.id == drawing_id))
    drawing = result.scalars().unique().first()
    if not drawing:
        raise HTTPException(404, "Drawing not found")
    resp = DrawingResponse.model_validate(drawing)
    resp.references = [
        {"id": r.id, "source_drawing_id": r.source_drawing_id, "target_drawing_id": r.target_drawing_id,
         "reference_type": r.reference_type, "notes": r.notes, "created_at": r.created_at}
        for r in (drawing.source_references or [])
    ]
    return resp


@router.post("", response_model=DrawingResponse, status_code=201)
async def create_drawing(data: DrawingCreate, db: AsyncSession = Depends(get_db)):
    drawing = Drawing(**data.model_dump())
    db.add(drawing)
    await db.commit()
    await db.refresh(drawing)
    return DrawingResponse.model_validate(drawing)
