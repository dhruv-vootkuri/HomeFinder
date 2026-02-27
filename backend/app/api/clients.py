import uuid
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models.client import Client
from app.models.housing import HousingProgram, Application
from app.services import fastino_service, tavily_service, neo4j_service, ai_service
from app.schemas.client import ClientCreate, ClientOut, ClientUpdate
import json

router = APIRouter(prefix="/api/clients", tags=["clients"])


@router.get("", response_model=list[ClientOut])
async def list_clients(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Client).order_by(Client.created_at.desc()))
    return result.scalars().all()


@router.get("/{client_id}", response_model=ClientOut)
async def get_client(client_id: str, db: AsyncSession = Depends(get_db)):
    client = await db.get(Client, client_id)
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    return client


@router.post("", response_model=ClientOut)
async def create_client(data: ClientCreate, db: AsyncSession = Depends(get_db)):
    client = Client(id=str(uuid.uuid4()), **data.model_dump())
    db.add(client)
    await db.commit()
    await db.refresh(client)
    await neo4j_service.upsert_client(client.id, client.name, client.phone_number, client.location)
    return client


@router.patch("/{client_id}", response_model=ClientOut)
async def update_client(client_id: str, data: ClientUpdate, db: AsyncSession = Depends(get_db)):
    client = await db.get(Client, client_id)
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(client, field, value)
    await db.commit()
    await db.refresh(client)
    await neo4j_service.upsert_client(client.id, client.name, client.phone_number, client.location, client.urgency_score)
    return client


@router.post("/{client_id}/eligibility")
async def run_eligibility(client_id: str, db: AsyncSession = Depends(get_db)):
    client = await db.get(Client, client_id)
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")

    client_dict = {
        "name": client.name, "age": client.age, "location": client.location,
        "family_size": client.family_size, "has_children": client.has_children,
        "veteran_status": client.veteran_status, "disability_status": client.disability_status,
        "monthly_income": client.monthly_income, "employment_status": client.employment_status,
        "current_situation": client.current_situation, "length_of_homelessness": client.length_of_homelessness,
        "citizenship_status": client.citizenship_status, "existing_benefits": client.existing_benefits,
        "criminal_history": client.criminal_history, "health_conditions": client.health_conditions,
        "has_id": client.has_id, "has_proof_of_income": client.has_proof_of_income,
        "phone_number": client.phone_number,
    }

    eligibility = await fastino_service.classify_eligibility(client_dict)
    client.eligibility_scores = eligibility
    client.status = "complete"
    await db.commit()

    # Update Neo4j with eligibility links
    for prog_id, result in eligibility.items():
        prog_name = result.get("program_name", prog_id)
        await neo4j_service.upsert_housing_program(prog_id, prog_name, "", "", client.location)
        await neo4j_service.link_eligibility(client_id, prog_id, result.get("confidence", 0), result.get("eligible", False))

    f1_metrics = None
    if client.f1_ground_truth:
        f1_metrics = fastino_service.compute_f1_score(eligibility, client.f1_ground_truth)

    return {"eligibility": eligibility, "f1_metrics": f1_metrics}


@router.post("/{client_id}/search")
async def search_housing(client_id: str, db: AsyncSession = Depends(get_db)):
    client = await db.get(Client, client_id)
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")

    client_dict = {
        "name": client.name, "location": client.location, "veteran_status": client.veteran_status,
        "disability_status": client.disability_status, "has_children": client.has_children,
        "monthly_income": client.monthly_income, "age": client.age, "family_size": client.family_size,
    }

    programs = await tavily_service.search_housing_programs(client_dict)

    # Save to DB and Neo4j
    saved = []
    for p in programs:
        existing = await db.execute(select(HousingProgram).where(HousingProgram.url == p.get("url")))
        existing = existing.scalar_one_or_none()
        if not existing:
            prog = HousingProgram(
                id=p["id"], name=p["name"], url=p.get("url"), description=p.get("description"),
                organization=p.get("organization"), program_type=p.get("program_type"),
                location=p.get("location"), relevancy_score=p.get("relevancy_score"),
                tavily_source=p.get("tavily_source", True),
                searched_for_client_id=client_id,
            )
            db.add(prog)
            saved.append(prog)
            await neo4j_service.upsert_housing_program(
                p["id"], p["name"], p.get("organization", ""), p.get("program_type", ""), p.get("location")
            )

    await db.commit()
    return {"programs": programs, "count": len(programs)}


@router.post("/{client_id}/apply/{program_id}")
async def apply_to_program(client_id: str, program_id: str, db: AsyncSession = Depends(get_db)):
    from app.services import yutori_service
    client = await db.get(Client, client_id)
    program = await db.get(HousingProgram, program_id)
    if not client or not program:
        raise HTTPException(status_code=404, detail="Client or program not found")

    client_dict = {
        "name": client.name, "phone_number": client.phone_number, "age": client.age,
        "family_size": client.family_size, "monthly_income": client.monthly_income,
        "veteran_status": client.veteran_status, "disability_status": client.disability_status,
        "has_children": client.has_children, "current_situation": client.current_situation,
        "location": client.location,
    }
    program_dict = {"name": program.name, "url": program.url, "application_url": program.application_url}

    result = await yutori_service.submit_application(client_dict, program_dict)

    app = Application(
        id=str(uuid.uuid4()), client_id=client_id, program_id=program_id,
        status="submitted" if result["status"] != "failed" else "failed",
        yutori_job_id=result.get("job_id"),
        yutori_status=result.get("status"),
        submission_notes=result.get("message"),
    )
    db.add(app)
    await db.commit()

    await neo4j_service.link_application(client_id, program_id, app.status, str(app.submitted_at))
    return {"application": {"id": app.id, "status": app.status, "yutori_job_id": app.yutori_job_id}, "yutori_result": result}


@router.get("/{client_id}/summary")
async def get_client_summary(client_id: str, db: AsyncSession = Depends(get_db)):
    client = await db.get(Client, client_id)
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    client_dict = {k: getattr(client, k) for k in ["name", "age", "location", "family_size", "veteran_status",
        "disability_status", "monthly_income", "current_situation", "length_of_homelessness", "health_conditions"]}
    summary = await ai_service.build_client_summary(client_dict)
    return {"summary": summary}


@router.post("/{client_id}/ground-truth")
async def set_ground_truth(client_id: str, ground_truth: dict, db: AsyncSession = Depends(get_db)):
    """Set ground truth eligibility labels for F1 scoring."""
    client = await db.get(Client, client_id)
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    client.f1_ground_truth = ground_truth
    await db.commit()
    f1 = None
    if client.eligibility_scores:
        f1 = fastino_service.compute_f1_score(client.eligibility_scores, ground_truth)
    return {"f1_metrics": f1}


@router.get("/programs/list")
async def list_program_criteria():
    return fastino_service.get_program_list()
