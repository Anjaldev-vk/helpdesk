from fastapi import Depends, FastAPI

from auth import get_current_user_id, get_membership

app = FastAPI(title="Helpdesk AI Service")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/me")
def me(user_id: int = Depends(get_current_user_id)):
    return {"user_id": user_id}


@app.get("/orgs/{org_id}/access")
def access(member: dict = Depends(get_membership)):
    return member
