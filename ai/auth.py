import os
from pathlib import Path

import httpx
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

PUBLIC_KEY = (Path(__file__).resolve().parent.parent / "keys" / "jwt_public.pem").read_text()
bearer = HTTPBearer()


def get_current_user_id(
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
) -> int:
    try:
        payload = jwt.decode(
            credentials.credentials, PUBLIC_KEY,
            algorithms=["RS256"], options={"require": ["exp"]},
        )
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    if payload.get("token_type") != "access":
        raise HTTPException(status_code=401, detail="Access token required")
    return int(payload["user_id"])


CORE_URL = os.getenv("CORE_URL", "http://127.0.0.1:8000")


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
        response.raise_for_status()
    except httpx.HTTPError:
        raise HTTPException(status_code=503, detail="Could not check access")

    for org in response.json()["organizations"]:
        if org["id"] == org_id:
            return {"user_id": user_id, "org_id": org_id, "role": org["role"]}

    raise HTTPException(status_code=403, detail="Not a member of this organization")
