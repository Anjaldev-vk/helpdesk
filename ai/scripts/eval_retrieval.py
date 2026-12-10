import asyncio
import sys
from pathlib import Path

SERVICE_DIR = Path(__file__).resolve().parent.parent
if str(SERVICE_DIR) not in sys.path:
    sys.path.insert(0, str(SERVICE_DIR))

from app.db import SessionLocal, engine  # noqa: E402
from app.routers.search import retrieve  # noqa: E402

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


async def main():
    top1 = top3 = 0
    async with SessionLocal() as session:
        for question, expected in CASES:
            rows = await retrieve(session, ORG_ID, question)
            files = [r.filename for r in rows]
            top1 += files[:1] == [expected]
            top3 += expected in files
            if files[:1] != [expected]:
                print(f"MISS: {question!r} -> {files} (expected {expected})")
    print(f"top-1: {top1}/{len(CASES)}  top-3: {top3}/{len(CASES)}")
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
