from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import get_settings
from app.database import init_db
from app.services.neo4j_service import ensure_constraints, close_driver
from app.api import clients, calls, housing, graph

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    try:
        await ensure_constraints()
    except Exception as e:
        print(f"Neo4j constraint setup skipped (check credentials): {e}")
    yield
    await close_driver()


app = FastAPI(
    title="HomeFinder API",
    description="Homeless housing assistance platform — voice intake, eligibility classification, and referral graph",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url, "http://localhost:5173", "http://localhost:3000", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(clients.router)
app.include_router(calls.router)
app.include_router(housing.router)
app.include_router(graph.router)


@app.get("/health")
async def health():
    return {"status": "ok", "service": "HomeFinder API"}
