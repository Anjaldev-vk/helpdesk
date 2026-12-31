import os
from pathlib import Path

from dotenv import load_dotenv

SERVICE_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = SERVICE_DIR.parent

load_dotenv(ROOT_DIR / ".env")

DATABASE_URL = os.environ["AI_DATABASE_URL"]
CORE_URL = os.getenv("CORE_URL", "http://127.0.0.1:8000")
QDRANT_URL = os.getenv("QDRANT_URL", "")
VECTOR_STORE = os.getenv("VECTOR_STORE", "pgvector").lower()
DYNAMODB_ENDPOINT_URL = os.getenv("DYNAMODB_ENDPOINT_URL", "")
DYNAMODB_TABLE = os.getenv("DYNAMODB_TABLE", "agent_runs")
PUBLIC_KEY_PATH = (
    Path(os.environ["JWT_KEYS_DIR"]) / "jwt_public.pem"
    if "JWT_KEYS_DIR" in os.environ
    else ROOT_DIR / "keys" / "jwt_public.pem"
)
