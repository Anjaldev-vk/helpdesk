from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from prometheus_fastapi_instrumentator import Instrumentator

from app.auth import get_current_user_id, get_membership
from app.routers.agent_runs import router as agent_runs_router
from app.routers.documents import router as documents_router
from app.routers.rag import router as rag_router
from app.routers.search import router as search_router
from app.routers.transcribe import router as transcribe_router
from app.vector_store import close_qdrant_store, init_qdrant_store


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await init_qdrant_store()
    try:
        yield
    finally:
        await close_qdrant_store()


app = FastAPI(title="Helpdesk AI Service", lifespan=lifespan)
Instrumentator(excluded_handlers=["/health", "/metrics"]).instrument(app).expose(
    app, include_in_schema=False
)
app.include_router(documents_router)
app.include_router(search_router)
app.include_router(rag_router)
app.include_router(transcribe_router)
app.include_router(agent_runs_router)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/me")
def me(user_id: int = Depends(get_current_user_id)):
    return {"user_id": user_id}


@app.get("/orgs/{org_id}/access")
def access(member: dict = Depends(get_membership)):
    return member
