from fastapi import Depends, FastAPI

from app.auth import get_current_user_id, get_membership
from app.routers.documents import router as documents_router
from app.routers.rag import router as rag_router
from app.routers.search import router as search_router
from app.routers.transcribe import router as transcribe_router

app = FastAPI(title="Helpdesk AI Service")
app.include_router(documents_router)
app.include_router(search_router)
app.include_router(rag_router)
app.include_router(transcribe_router)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/me")
def me(user_id: int = Depends(get_current_user_id)):
    return {"user_id": user_id}


@app.get("/orgs/{org_id}/access")
def access(member: dict = Depends(get_membership)):
    return member
