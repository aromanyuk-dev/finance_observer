import json
import logging
from typing import Optional

import aio_pika

from reports.config.config import AppSettings
from reports.domain.outbox.outbox_event import OutboxEvent
from reports.ports.event_publisher import EventPublisherPort

logger = logging.getLogger(__name__)


class RabbitMQEventPublisher(EventPublisherPort):
    def __init__(self, settings: AppSettings):
        self._settings = settings
        self._connection: Optional[aio_pika.abc.AbstractRobustConnection] = None
        self._channel: Optional[aio_pika.abc.AbstractRobustChannel] = None
        self._exchange: Optional[aio_pika.abc.AbstractRobustExchange] = None

    async def publish(self, event: OutboxEvent) -> None:
        exchange = await self._ensure_exchange()
        message = self._build_message(event)
        await exchange.publish(message, routing_key=event.event_type)

    async def close(self) -> None:
        if self._connection is None:
            return
        await self._connection.close()
        self._connection = None
        self._channel = None
        self._exchange = None

    async def _ensure_exchange(self) -> aio_pika.abc.AbstractRobustExchange:
        if self._exchange is not None:
            return self._exchange
        self._connection = await aio_pika.connect_robust(self._settings.RABBITMQ_URL)
        self._channel = await self._connection.channel(publisher_confirms=True)
        self._exchange = await self._channel.declare_exchange(
            name=self._settings.RABBITMQ_EXCHANGE,
            type=aio_pika.ExchangeType.TOPIC,
            durable=True,
        )
        return self._exchange

    @staticmethod
    def _build_message(event: OutboxEvent) -> aio_pika.Message:
        body = json.dumps(
            {
                "event_id": str(event.id),
                "event_type": event.event_type,
                "aggregate_type": event.aggregate_type,
                "aggregate_id": event.aggregate_id,
                "payload": event.payload,
            },
            ensure_ascii=False,
            default=str,
        ).encode("utf-8")
        return aio_pika.Message(
            body=body,
            content_type="application/json",
            delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
            message_id=str(event.id),
            headers={"event_type": event.event_type},
        )
