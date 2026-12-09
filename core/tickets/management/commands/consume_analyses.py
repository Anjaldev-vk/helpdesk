import json
import logging

from confluent_kafka import Consumer
from django.conf import settings
from django.core.management.base import BaseCommand

from tickets.analysis import apply_ticket_analyzed

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Consume ticket.analyzed events and store the AI results on tickets"

    def handle(self, *args, **options):
        consumer = Consumer({
            "bootstrap.servers": settings.KAFKA_BOOTSTRAP_SERVERS,
            "group.id": "core-analysis-consumer",
            "enable.auto.commit": False,
            "auto.offset.reset": "earliest",
        })
        consumer.subscribe(["ticket.analyzed"])
        self.stdout.write("Listening on ticket.analyzed ...")
        try:
            while True:
                message = consumer.poll(1.0)
                if message is None:
                    continue
                if message.error():
                    logger.error("Kafka error: %s", message.error())
                    continue
                try:
                    apply_ticket_analyzed(json.loads(message.value()))
                except (ValueError, KeyError, TypeError) as error:
                    # A bad message can never succeed, so skip it. A real system would dead-letter it.
                    logger.error("Skipping bad message at offset %s: %s", message.offset(), error)
                # Unexpected errors (like the database being down) crash the process
                # before this line, so the message is retried on restart
                consumer.commit(message=message, asynchronous=False)
        except KeyboardInterrupt:
            pass
        finally:
            consumer.close()
