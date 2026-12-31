import sys
from pathlib import Path

SERVICE_DIR = Path(__file__).resolve().parent.parent
if str(SERVICE_DIR) not in sys.path:
    sys.path.insert(0, str(SERVICE_DIR))

from app.agent_runs import ensure_table  # noqa: E402
from app.config import DYNAMODB_TABLE  # noqa: E402

if __name__ == "__main__":
    ensure_table()
    print(f"DynamoDB table '{DYNAMODB_TABLE}' is ready with 30-day TTL on 'expires_at'.")
