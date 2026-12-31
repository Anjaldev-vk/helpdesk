import asyncio
import sys
from pathlib import Path

from sqlalchemy import select

SERVICE_DIR = Path(__file__).resolve().parent.parent
if str(SERVICE_DIR) not in sys.path:
    sys.path.insert(0, str(SERVICE_DIR))

from app.db import SessionLocal, engine  # noqa: E402
from app.models import Chunk, Document  # noqa: E402
from app.vector_store import ChunkRecord, get_qdrant_store  # noqa: E402

BATCH_SIZE = 200


async def rebuild() -> int:
    store = get_qdrant_store()
    total = 0
    try:
        await store.ensure_collection()
        async with SessionLocal() as session:
            result = await session.execute(
                select(Chunk, Document.filename)
                .join(Document, Document.id == Chunk.document_id)
                .order_by(Chunk.id)
            )
            batch: list[ChunkRecord] = []
            for chunk, filename in result.all():
                batch.append(
                    ChunkRecord(
                        id=chunk.id,
                        org_id=chunk.org_id,
                        document_id=chunk.document_id,
                        filename=filename,
                        text=chunk.text,
                        embedding=[float(x) for x in chunk.embedding],
                    )
                )
                if len(batch) >= BATCH_SIZE:
                    await store.upsert_chunks(batch)
                    total += len(batch)
                    batch.clear()
            if batch:
                await store.upsert_chunks(batch)
                total += len(batch)
    finally:
        await store.close()
        await engine.dispose()
    print(f"Rebuilt Qdrant collection with {total} chunks.")
    return total


if __name__ == "__main__":
    asyncio.run(rebuild())
