import json
import logging

from celery import shared_task
from django.conf import settings
from django.db import transaction
from django.utils import timezone

from .models import OutboxEvent

logger = logging.getLogger(__name__)


def get_producer():
    from confluent_kafka import Producer

    return Producer({
        "bootstrap.servers": settings.KAFKA_BOOTSTRAP_SERVERS,
        "acks": "all",
        "enable.idempotence": True,
        "message.timeout.ms": 10000,  # fail fast when Kafka is down
    })


@shared_task
def publish_outbox_events(batch_size=100):
    with transaction.atomic():
        # skip_locked: two workers never grab the same rows
        events = list(
            OutboxEvent.objects.select_for_update(skip_locked=True)
            .filter(published_at=None)
            .order_by("id")[:batch_size]
        )
        if not events:
            return 0

        delivered = set()
        producer = get_producer()
        for event in events:
            def on_delivery(error, message, event_id=event.id):
                if error is None:
                    delivered.add(event_id)
                else:
                    logger.warning("Kafka delivery failed for event %s: %s", event_id, error)

            producer.produce(
                event.topic,
                key=event.key.encode(),
                value=json.dumps(event.payload).encode(),
                on_delivery=on_delivery,
            )
        producer.flush(15)

        OutboxEvent.objects.filter(id__in=delivered).update(published_at=timezone.now())
    return len(delivered)
