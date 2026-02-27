from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models.housing import HousingProgram, Application
from app.services.yutori_service import get_job_status

router = APIRouter(prefix="/api/housing", tags=["housing"])


@router.get("/programs")
async def list_programs(client_id: str = None, db: AsyncSession = Depends(get_db)):
    query = select(HousingProgram)
    if client_id:
        query = query.where(HousingProgram.searched_for_client_id == client_id)
    result = await db.execute(query.order_by(HousingProgram.relevancy_score.desc()))
    programs = result.scalars().all()
    return [
        {
            "id": p.id, "name": p.name, "organization": p.organization, "description": p.description,
            "url": p.url, "program_type": p.program_type, "location": p.location,
            "relevancy_score": p.relevancy_score, "capacity": p.capacity, "application_url": p.application_url,
        }
        for p in programs
    ]


@router.get("/applications/{client_id}")
async def list_applications(client_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Application, HousingProgram)
        .join(HousingProgram, Application.program_id == HousingProgram.id)
        .where(Application.client_id == client_id)
        .order_by(Application.submitted_at.desc())
    )
    rows = result.all()
    return [
        {
            "id": app.id, "status": app.status, "submitted_at": str(app.submitted_at),
            "yutori_job_id": app.yutori_job_id, "yutori_status": app.yutori_status,
            "program": {"id": prog.id, "name": prog.name, "url": prog.url},
        }
        for app, prog in rows
    ]


@router.get("/applications/status/{job_id}")
async def check_yutori_status(job_id: str):
    result = await get_job_status(job_id)
    return result
