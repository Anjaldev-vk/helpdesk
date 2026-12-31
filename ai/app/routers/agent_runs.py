import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.security import HTTPAuthorizationCredentials

from app.agent_runs import query_ticket_runs
from app.auth import bearer, get_membership
from app.config import CORE_URL

router = APIRouter(tags=["agent-runs"])


async def verify_ticket_in_org(org_id: int, ticket_id: int, token: str) -> None:
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(
                f"{CORE_URL}/api/orgs/{org_id}/tickets/{ticket_id}/",
                headers={"Authorization": f"Bearer {token}"},
            )
    except httpx.HTTPError as error:
        raise HTTPException(503, "Could not verify ticket") from error

    if response.status_code == 404:
        raise HTTPException(404, "Ticket not found")
    if response.status_code in (401, 403):
        raise HTTPException(response.status_code, "Not authorized to access this ticket")
    if response.status_code >= 400:
        raise HTTPException(503, "Could not verify ticket")


@router.get("/orgs/{org_id}/tickets/{ticket_id}/agent-runs")
async def list_agent_runs(
    org_id: int,
    ticket_id: int,
    limit: int = Query(default=10, ge=1, le=50),
    member: dict = Depends(get_membership),
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
):
    if member["role"] == "member":
        raise HTTPException(403, "Only agents and owners can view agent runs")
    await verify_ticket_in_org(member["org_id"], ticket_id, credentials.credentials)
    try:
        return await query_ticket_runs(
            org_id=member["org_id"], ticket_id=ticket_id, limit=limit
        )
    except Exception as error:
        raise HTTPException(503, "Agent run history is unavailable") from error
