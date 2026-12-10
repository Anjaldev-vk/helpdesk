import httpx
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import CORE_URL, PUBLIC_KEY_PATH

PUBLIC_KEY = PUBLIC_KEY_PATH.read_text()
bearer = HTTPBearer()


def get_current_user_id(
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
) -> int:
    try:
        payload = jwt.decode(
            credentials.credentials,
            PUBLIC_KEY,
            algorithms=["RS256"],
            options={"require": ["exp"]},
        )
    except jwt.InvalidTokenError as error:
        raise HTTPException(status_code=401, detail="Invalid or expired token") from error
    if payload.get("token_type") != "access":
        raise HTTPException(status_code=401, detail="Access token required")
    return int(payload["user_id"])


def get_membership(
    org_id: int,
    user_id: int = Depends(get_current_user_id),
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
) -> dict:
    try:
        response = httpx.get(
            f"{CORE_URL}/api/auth/me/",
            headers={"Authorization": f"Bearer {credentials.credentials}"},
            timeout=5,
        )
    except httpx.HTTPError as error:
        raise HTTPException(status_code=503, detail="Could not check access") from error

    if response.status_code in (401, 403):
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    if response.status_code >= 400:
        raise HTTPException(status_code=503, detail="Could not check access")

    for org in response.json()["organizations"]:
        if org["id"] == org_id:
            return {"user_id": user_id, "org_id": org_id, "role": org["role"]}

    raise HTTPException(status_code=403, detail="Not a member of this organization")
