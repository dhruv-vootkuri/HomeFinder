from fastapi import APIRouter, HTTPException
from app.services import neo4j_service

router = APIRouter(prefix="/api/graph", tags=["graph"])


@router.get("/{client_id}")
async def get_client_graph(client_id: str):
    """Return Neo4j subgraph for a client as {nodes, links} for D3 visualization."""
    try:
        graph = await neo4j_service.get_client_graph(client_id)
        return graph
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Graph query failed: {str(e)}")
