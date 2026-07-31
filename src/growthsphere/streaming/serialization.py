"""JSON serialization and topic-aware event validation."""

import json
from collections.abc import Mapping
from typing import Any

from pydantic import BaseModel

from growthsphere.streaming.config import TopicConfig
from growthsphere.streaming.models import (
    CustomerEventPayload,
    EventEnvelope,
    EventType,
    OrderEventPayload,
    WebsiteEventPayload,
)

PAYLOAD_MODELS: Mapping[
    EventType,
    type[BaseModel],
] = {
    EventType.CUSTOMER_SNAPSHOT: CustomerEventPayload,
    EventType.ORDER_CREATED: OrderEventPayload,
    EventType.WEBSITE_INTERACTION: WebsiteEventPayload,
}


def encode_event(
    event: EventEnvelope,
) -> bytes:
    """Serialize one validated event envelope as compact UTF-8 JSON."""

    return event.model_dump_json().encode("utf-8")


def expected_event_type(
    topic: str,
    topics: TopicConfig,
) -> EventType:
    """Return the only event type accepted on a business topic."""

    mapping = {
        topics.customers: EventType.CUSTOMER_SNAPSHOT,
        topics.orders: EventType.ORDER_CREATED,
        topics.website: EventType.WEBSITE_INTERACTION,
    }

    try:
        return mapping[topic]
    except KeyError as error:
        raise ValueError(f"No business-event contract is registered for topic: {topic}") from error


def decode_and_validate_event(
    topic: str,
    raw_value: bytes,
    topics: TopicConfig,
) -> EventEnvelope:
    """Decode JSON and validate its envelope and typed payload."""

    try:
        decoded: Any = json.loads(raw_value.decode("utf-8"))
    except (
        UnicodeDecodeError,
        json.JSONDecodeError,
    ) as error:
        raise ValueError("Message value is not valid UTF-8 JSON.") from error

    envelope = EventEnvelope.model_validate(decoded)

    expected_type = expected_event_type(
        topic,
        topics,
    )

    if envelope.event_type is not expected_type:
        raise ValueError(
            f"Topic {topic} requires "
            f"event_type={expected_type.value}, "
            f"received {envelope.event_type.value}."
        )

    payload_model = PAYLOAD_MODELS[envelope.event_type]

    validated_payload = payload_model.model_validate(envelope.payload)

    return envelope.model_copy(update={"payload": (validated_payload.model_dump(mode="json"))})
