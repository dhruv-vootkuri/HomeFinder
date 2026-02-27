"""
Neo4j graph service — builds and queries the referral graph.

Nodes: Client, HousingProgram, CallSession, Location
Relationships:
  (Client)-[:HAD_CALL]->(CallSession)
  (Client)-[:LOCATED_IN]->(Location)
  (Client)-[:ELIGIBLE_FOR {confidence}]->(HousingProgram)
  (Client)-[:APPLIED_TO {status, submitted_at}]->(HousingProgram)
  (HousingProgram)-[:LOCATED_IN]->(Location)
  (HousingProgram)-[:SIMILAR_TO]->(HousingProgram)
"""
from typing import Optional
from neo4j import AsyncGraphDatabase, AsyncDriver
from app.config import get_settings

settings = get_settings()
_driver: Optional[AsyncDriver] = None


async def get_driver() -> AsyncDriver:
    global _driver
    if _driver is None:
        _driver = AsyncGraphDatabase.driver(
            settings.neo4j_uri,
            auth=(settings.neo4j_username, settings.neo4j_password),
        )
    return _driver


async def close_driver():
    global _driver
    if _driver:
        await _driver.close()
        _driver = None


async def ensure_constraints():
    driver = await get_driver()
    async with driver.session() as session:
        await session.run("CREATE CONSTRAINT client_id IF NOT EXISTS FOR (c:Client) REQUIRE c.id IS UNIQUE")
        await session.run("CREATE CONSTRAINT program_id IF NOT EXISTS FOR (p:HousingProgram) REQUIRE p.id IS UNIQUE")
        await session.run("CREATE CONSTRAINT call_id IF NOT EXISTS FOR (cs:CallSession) REQUIRE cs.id IS UNIQUE")


async def upsert_client(client_id: str, name: str, phone: str, location: str = None, urgency_score: float = None):
    driver = await get_driver()
    async with driver.session() as session:
        await session.run(
            """
            MERGE (c:Client {id: $id})
            SET c.name = $name, c.phone = $phone, c.urgency_score = $urgency_score, c.updated_at = timestamp()
            """,
            id=client_id, name=name or "Unknown", phone=phone, urgency_score=urgency_score
        )
        if location:
            await session.run(
                """
                MERGE (l:Location {name: $location})
                WITH l
                MATCH (c:Client {id: $client_id})
                MERGE (c)-[:LOCATED_IN]->(l)
                """,
                location=location, client_id=client_id
            )


async def upsert_call_session(call_id: str, client_id: str, status: str, duration: float = None):
    driver = await get_driver()
    async with driver.session() as session:
        await session.run(
            """
            MERGE (cs:CallSession {id: $id})
            SET cs.status = $status, cs.duration = $duration
            WITH cs
            MATCH (c:Client {id: $client_id})
            MERGE (c)-[:HAD_CALL]->(cs)
            """,
            id=call_id, client_id=client_id, status=status, duration=duration
        )


async def upsert_housing_program(program_id: str, name: str, org: str, program_type: str, location: str = None, url: str = None):
    driver = await get_driver()
    async with driver.session() as session:
        await session.run(
            """
            MERGE (p:HousingProgram {id: $id})
            SET p.name = $name, p.organization = $org, p.type = $program_type, p.url = $url, p.updated_at = timestamp()
            """,
            id=program_id, name=name, org=org or "", program_type=program_type or "", url=url or ""
        )
        if location:
            await session.run(
                """
                MERGE (l:Location {name: $location})
                WITH l
                MATCH (p:HousingProgram {id: $program_id})
                MERGE (p)-[:LOCATED_IN]->(l)
                """,
                location=location, program_id=program_id
            )


async def link_eligibility(client_id: str, program_id: str, confidence: float, eligible: bool):
    driver = await get_driver()
    async with driver.session() as session:
        if eligible:
            await session.run(
                """
                MATCH (c:Client {id: $client_id}), (p:HousingProgram {id: $program_id})
                MERGE (c)-[r:ELIGIBLE_FOR]->(p)
                SET r.confidence = $confidence, r.updated_at = timestamp()
                """,
                client_id=client_id, program_id=program_id, confidence=confidence
            )
        else:
            await session.run(
                """
                MATCH (c:Client {id: $client_id})-[r:ELIGIBLE_FOR]->(p:HousingProgram {id: $program_id})
                DELETE r
                """,
                client_id=client_id, program_id=program_id
            )


async def link_application(client_id: str, program_id: str, status: str, submitted_at: str):
    driver = await get_driver()
    async with driver.session() as session:
        await session.run(
            """
            MATCH (c:Client {id: $client_id}), (p:HousingProgram {id: $program_id})
            MERGE (c)-[r:APPLIED_TO]->(p)
            SET r.status = $status, r.submitted_at = $submitted_at
            """,
            client_id=client_id, program_id=program_id, status=status, submitted_at=submitted_at
        )


async def link_similar_programs(program_id_a: str, program_id_b: str, reason: str = ""):
    driver = await get_driver()
    async with driver.session() as session:
        await session.run(
            """
            MATCH (a:HousingProgram {id: $a}), (b:HousingProgram {id: $b})
            MERGE (a)-[r:SIMILAR_TO]->(b)
            SET r.reason = $reason
            """,
            a=program_id_a, b=program_id_b, reason=reason
        )


async def get_client_graph(client_id: str) -> dict:
    """Return the full subgraph for a client as {nodes, links} for visualization."""
    driver = await get_driver()
    async with driver.session() as session:
        result = await session.run(
            """
            MATCH (c:Client {id: $client_id})
            OPTIONAL MATCH (c)-[r1:HAD_CALL]->(cs:CallSession)
            OPTIONAL MATCH (c)-[r2:LOCATED_IN]->(l:Location)
            OPTIONAL MATCH (c)-[r3:ELIGIBLE_FOR]->(p:HousingProgram)
            OPTIONAL MATCH (c)-[r4:APPLIED_TO]->(pa:HousingProgram)
            OPTIONAL MATCH (p)-[r5:LOCATED_IN]->(pl:Location)
            RETURN c, cs, l, p, pa, pl,
                   r1, r2, r3, r4, r5
            """,
            client_id=client_id
        )
        nodes = {}
        links = []

        async for record in result:
            def add_node(node, label):
                if node is None:
                    return
                nid = node.get("id") or node.element_id
                if nid not in nodes:
                    nodes[nid] = {"id": nid, "label": label, "properties": dict(node)}

            add_node(record["c"], "Client")
            add_node(record["cs"], "CallSession")
            add_node(record["l"], "Location")
            add_node(record["p"], "HousingProgram")
            add_node(record["pa"], "HousingProgram")
            add_node(record["pl"], "Location")

            def add_rel(rel, source_node, target_node):
                if rel is None or source_node is None or target_node is None:
                    return
                src = source_node.get("id") or source_node.element_id
                tgt = target_node.get("id") or target_node.element_id
                links.append({
                    "source": src,
                    "target": tgt,
                    "type": rel.type,
                    "properties": dict(rel)
                })

            add_rel(record["r1"], record["c"], record["cs"])
            add_rel(record["r2"], record["c"], record["l"])
            add_rel(record["r3"], record["c"], record["p"])
            add_rel(record["r4"], record["c"], record["pa"])
            add_rel(record["r5"], record["p"], record["pl"])

        return {"nodes": list(nodes.values()), "links": links}
