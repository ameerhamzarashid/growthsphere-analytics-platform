# Stage 4 — Kafka Streaming Ingestion

## Objective

Stage 4 introduces event-driven ingestion through Apache Kafka.

The stage replays selected Stage 2 customer, order and digital-event records as versioned Kafka messages. A consumer validates each message, writes valid events to an append-only JSONL sink, publishes invalid messages to a dead-letter topic, commits Kafka offsets manually and records a local checkpoint snapshot.

## Local architecture

```text
Stage 2 Parquet sources
        |
        v
GrowthSphere producer
        |
        +-------------------------------+
        |               |               |
        v               v               v
customer-events    order-events    website-events
        \               |               /
         \              |              /
          +------ GrowthSphere consumer
                         |
             +-----------+-----------+
             |                       |
             v                       v
     validated JSONL sink      dead-letter topic
             |
             v
    committed Kafka offsets
    and checkpoint snapshot