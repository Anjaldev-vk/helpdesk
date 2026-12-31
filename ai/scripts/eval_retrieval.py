import asyncio
import sys
import time
from pathlib import Path

SERVICE_DIR = Path(__file__).resolve().parent.parent
if str(SERVICE_DIR) not in sys.path:
    sys.path.insert(0, str(SERVICE_DIR))

from app.db import SessionLocal, engine  # noqa: E402
from app.routers.search import retrieve  # noqa: E402
from app.vector_store import close_qdrant_store, init_qdrant_store  # noqa: E402

ORG_ID = 1
CASES = [
    ("I can't reach the office network", "vpn.md"),
    ("Internal dashboards won't load from home even though my Wi-Fi works", "vpn.md"),
    ("My security token timed out while signing in remotely", "vpn.md"),
    ("How many holidays can I take?", "leave.md"),
    ("Can I roll unused days off into next year?", "leave.md"),
    ("I caught the flu and need to stay in bed today", "leave.md"),
    ("When will my salary arrive?", "payroll.md"),
    ("I switched banks and need my paycheck sent somewhere else", "payroll.md"),
    ("Where can I download my tax statement from last year?", "payroll.md"),
    ("Do we get paid early if payday lands on a weekend?", "payroll.md"),
    ("My screen cracked on the train, how do I get a temporary machine?", "laptop.md"),
    ("Is there a budget for buying an external monitor at home?", "laptop.md"),
    ("My work computer is over three years old and super slow", "laptop.md"),
    ("I got locked out after typing the wrong credentials too many times", "password.md"),
    ("How do I set up a physical security key for my account?", "password.md"),
    ("I forgot my login phrase and can't open my email", "password.md"),
    ("Where do I send photos of my dinner bills from the client trip?", "expenses.md"),
    ("Do I need manager sign-off before booking an expensive flight?", "expenses.md"),
    ("How soon after a trip do I need to file my receipts?", "expenses.md"),
    ("What happens if I lose a receipt for a small cab ride?", "expenses.md"),
]


async def evaluate(backend: str):
    top1 = top3 = 0
    total_ms = 0.0
    async with SessionLocal() as session:
        # Warm up query embedding and backend connection before timing
        await retrieve(session, ORG_ID, CASES[0][0], backend=backend)
        for question, expected in CASES:
            t0 = time.perf_counter()
            rows = await retrieve(session, ORG_ID, question, backend=backend)
            total_ms += (time.perf_counter() - t0) * 1000
            files = [r.filename for r in rows]
            top1 += files[:1] == [expected]
            top3 += expected in files
            if files[:1] != [expected]:
                print(f"[{backend}] MISS: {question!r} -> {files} (expected {expected})")
    avg_ms = total_ms / len(CASES)
    print(
        f"{backend}: top-1={top1}/{len(CASES)}  top-3={top3}/{len(CASES)}  "
        f"total={total_ms:.1f}ms  avg={avg_ms:.2f}ms/query"
    )


async def main():
    backends = sys.argv[1:] or ["pgvector", "qdrant"]
    if "qdrant" in backends:
        await init_qdrant_store()
    try:
        for backend in backends:
            await evaluate(backend)
    finally:
        await close_qdrant_store()
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
