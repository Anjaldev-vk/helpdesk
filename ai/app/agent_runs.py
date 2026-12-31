import asyncio
import logging
import os
import time
import uuid
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

import boto3
from boto3.dynamodb.conditions import Attr, Key
from botocore.exceptions import ClientError

from app.config import DYNAMODB_ENDPOINT_URL, DYNAMODB_TABLE

logger = logging.getLogger(__name__)

TTL_DAYS = 30
GSI_NAME = "ticket-runs-index"


def get_dynamodb_resource():
    endpoint_url = os.getenv("DYNAMODB_ENDPOINT_URL", DYNAMODB_ENDPOINT_URL) or None
    region = os.getenv("AWS_DEFAULT_REGION", "ap-south-1")
    kwargs: dict[str, Any] = {"region_name": region}
    if endpoint_url:
        kwargs["endpoint_url"] = endpoint_url
        kwargs["aws_access_key_id"] = os.getenv("AWS_ACCESS_KEY_ID") or "local"
        kwargs["aws_secret_access_key"] = os.getenv("AWS_SECRET_ACCESS_KEY") or "local"
    return boto3.resource("dynamodb", **kwargs)


def get_table():
    table_name = os.getenv("DYNAMODB_TABLE", DYNAMODB_TABLE)
    return get_dynamodb_resource().Table(table_name)


def new_run_id() -> str:
    return f"{datetime.now(UTC).isoformat()}#{uuid.uuid4()}"


def _to_plain(value: Any) -> Any:
    if isinstance(value, Decimal):
        return int(value) if value % 1 == 0 else float(value)
    if isinstance(value, list):
        return [_to_plain(v) for v in value]
    if isinstance(value, dict):
        return {k: _to_plain(v) for k, v in value.items()}
    return value


def ensure_table() -> None:
    resource = get_dynamodb_resource()
    client = resource.meta.client
    table_name = os.getenv("DYNAMODB_TABLE", DYNAMODB_TABLE)
    try:
        client.create_table(
            TableName=table_name,
            KeySchema=[
                {"AttributeName": "org_id", "KeyType": "HASH"},
                {"AttributeName": "run_id", "KeyType": "RANGE"},
            ],
            AttributeDefinitions=[
                {"AttributeName": "org_id", "AttributeType": "N"},
                {"AttributeName": "run_id", "AttributeType": "S"},
                {"AttributeName": "ticket_id", "AttributeType": "N"},
            ],
            GlobalSecondaryIndexes=[
                {
                    "IndexName": GSI_NAME,
                    "KeySchema": [
                        {"AttributeName": "ticket_id", "KeyType": "HASH"},
                        {"AttributeName": "run_id", "KeyType": "RANGE"},
                    ],
                    "Projection": {"ProjectionType": "ALL"},
                }
            ],
            BillingMode="PAY_PER_REQUEST",
        )
        client.get_waiter("table_exists").wait(TableName=table_name)
    except ClientError as exc:
        if exc.response.get("Error", {}).get("Code") != "ResourceInUseException":
            raise

    ttl = client.describe_time_to_live(TableName=table_name).get(
        "TimeToLiveDescription", {}
    )
    if ttl.get("TimeToLiveStatus") not in {"ENABLED", "ENABLING"}:
        client.update_time_to_live(
            TableName=table_name,
            TimeToLiveSpecification={"Enabled": True, "AttributeName": "expires_at"},
        )


def _put_item_sync(item: dict[str, Any]) -> None:
    get_table().put_item(Item=item)


def _query_ticket_runs_sync(
    org_id: int, ticket_id: int, limit: int
) -> list[dict[str, Any]]:
    now = int(time.time())
    response = get_table().query(
        IndexName=GSI_NAME,
        KeyConditionExpression=Key("ticket_id").eq(ticket_id),
        FilterExpression=Attr("org_id").eq(org_id) & Attr("expires_at").gt(now),
        ScanIndexForward=False,
        Limit=limit,
    )
    items = response.get("Items", [])
    return [_to_plain(item) for item in items[:limit]]


async def write_agent_run(
    *,
    org_id: int,
    ticket_id: int,
    status: str,
    model: str,
    latency_ms: int,
    steps: list[dict[str, Any]],
    error: str = "",
) -> None:
    item: dict[str, Any] = {
        "org_id": int(org_id),
        "run_id": new_run_id(),
        "ticket_id": int(ticket_id),
        "status": status,
        "model": model,
        "latency_ms": int(latency_ms),
        "steps": steps,
        "error": error[:300],
        "expires_at": int(time.time()) + TTL_DAYS * 86400,
    }
    try:
        await asyncio.to_thread(_put_item_sync, item)
    except Exception:
        logger.warning(
            "Failed to write agent run for org_id=%s ticket_id=%s",
            org_id,
            ticket_id,
            exc_info=True,
        )


async def query_ticket_runs(
    org_id: int, ticket_id: int, limit: int = 10
) -> list[dict[str, Any]]:
    return await asyncio.to_thread(_query_ticket_runs_sync, org_id, ticket_id, limit)
