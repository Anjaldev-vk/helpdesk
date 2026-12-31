import asyncio
import json
import logging
import os
import uuid
from datetime import UTC, datetime

from aiokafka import AIOKafkaConsumer, AIOKafkaProducer, TopicPartition
from prometheus_client import start_http_server

from app.agent import run_ticket_agent
from app.db import SessionLocal, engine
from app.metrics import dlq_events_total
from app.models import ProcessedEvent
from app.vector_store import close_qdrant_store, init_qdrant_store

logger = logging.getLogger("consumer")

BOOTSTRAP = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
IN_TOPIC = "ticket.created"
OUT_TOPIC = "ticket.analyzed"
DLQ_TOPIC = "ticket.created.dlq"
GROUP = "ai-ticket-analyzer"
MAX_ATTEMPTS = 3
RETRY_BASE_SECONDS = 2


def parse(raw: bytes) -> dict:
    event = json.loads(raw)
    str(event["event_id"])
    data = event["data"]
    for field in ("ticket_id", "org_id", "title", "description"):
        if field not in data:
            raise ValueError(f"missing {field}")
    return event


def envelope(topic: str, caused_by: str, data: dict) -> dict:
    return {
        "event_id": str(uuid.uuid4()),
        "type": topic,
        "caused_by": caused_by,
        "occurred_at": datetime.now(UTC).isoformat(),
        "data": data,
    }


async def send(producer, topic: str, key: str, payload: dict):
    await producer.send_and_wait(
        topic, key=key.encode(), value=json.dumps(payload).encode()
    )


async def already_processed(event_id: str) -> bool:
    async with SessionLocal() as session:
        return await session.get(ProcessedEvent, event_id) is not None


async def mark_processed(event_id: str):
    async with SessionLocal() as session:
        session.add(ProcessedEvent(event_id=event_id))
        await session.commit()


async def analyze(event: dict) -> dict:
    data = event["data"]
    async with SessionLocal() as session:
        state = await run_ticket_agent(
            session,
            org_id=data["org_id"],
            ticket_id=data["ticket_id"],
            title=data["title"],
            description=data["description"],
        )
    return {
        "ticket_id": data["ticket_id"],
        "org_id": data["org_id"],
        "category": state["category"],
        "priority": state["priority"],
        "draft": state["draft"],
        "sources": state["sources"],
        "needs_human": state["needs_human"],
    }


async def handle(message, producer):
    try:
        event = parse(message.value)
    except (ValueError, KeyError, TypeError):
        # Retrying can never fix a malformed message
        raw = message.value.decode(errors="replace")
        dlq_events_total.labels(reason="invalid_message").inc()
        await send(producer, DLQ_TOPIC, "invalid", {"error": "invalid message", "raw": raw})
        return

    event_id = str(event["event_id"])
    ticket_id = event["data"]["ticket_id"]

    if await already_processed(event_id):
        logger.info("Skipping duplicate event %s", event_id)
        return

    last_error = None
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            result = await analyze(event)
            break
        except Exception as error:  # deliberate: any failure is retried, then dead-lettered
            last_error = error
            logger.warning("Attempt %s failed for event %s: %s", attempt, event_id, error)
            await asyncio.sleep(RETRY_BASE_SECONDS ** attempt)
    else:
        dlq_events_total.labels(reason="analysis_failed").inc()
        await send(producer, DLQ_TOPIC, str(ticket_id), {"error": str(last_error), "event": event})
        return

    await send(producer, OUT_TOPIC, str(ticket_id), envelope(OUT_TOPIC, event_id, result))
    await mark_processed(event_id)
    logger.info("Analyzed ticket %s", ticket_id)


async def main():
    consumer = AIOKafkaConsumer(
        IN_TOPIC,
        bootstrap_servers=BOOTSTRAP,
        group_id=GROUP,
        enable_auto_commit=False,  # we commit only after the work is done
        auto_offset_reset="earliest",
    )
    producer = AIOKafkaProducer(
        bootstrap_servers=BOOTSTRAP, acks="all", enable_idempotence=True
    )
    start_http_server(int(os.environ.get("METRICS_PORT", "8002")))
    await init_qdrant_store()
    await consumer.start()
    await producer.start()
    try:
        async for message in consumer:
            await handle(message, producer)
            await consumer.commit(
                {TopicPartition(message.topic, message.partition): message.offset + 1}
            )
    finally:
        await consumer.stop()
        await producer.stop()
        await close_qdrant_store()
        await engine.dispose()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
