import os
from pathlib import Path

from dotenv import load_dotenv

SERVICE_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = SERVICE_DIR.parent

load_dotenv(ROOT_DIR / ".env")

DATABASE_URL = os.environ["AI_DATABASE_URL"]
CORE_URL = os.getenv("CORE_URL", "http://127.0.0.1:8000")
PUBLIC_KEY_PATH = ROOT_DIR / "keys" / "jwt_public.pem"
