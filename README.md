# AWS Streaming Pipeline

Event-driven ingestion on AWS: **Kinesis → Lambda (validate/enrich) → S3 (partitioned
Parquet) → Glue catalog**, with a dead-letter path for poison records and Terraform
for the infrastructure. Mirrors the event-pipeline patterns I've run with
Kafka/Lambda/AWS in production, expressed with native AWS services.

## Flow
```
Producers ─▶ Kinesis stream ─▶ Lambda consumer ─▶ S3 raw/ (dt=YYYY-MM-DD/hr=HH/)
                    │                │
                    │                └─ invalid ─▶ S3 quarantine/ + DLQ (SQS)
                    ▼
              Glue crawler ─▶ Athena / Redshift Spectrum queries
```

## What's in here
- `src/consumer.py` — Lambda handler: decode, validate against schema, partition, write.
- `src/schema.py` — event contract + validation (no silent drops).
- `infra/main.tf` — Kinesis stream, Lambda, S3 buckets, SQS DLQ, IAM least-privilege.
- `tests/test_consumer.py` — unit tests with mocked S3.

## Design decisions
- **At-least-once + idempotent writes**: deterministic S3 keys from event IDs, so
  Kinesis redelivery overwrites instead of duplicating.
- **Quarantine over crash**: one bad record never blocks the shard; it lands in
  quarantine with the validation error attached.
- **Partition by event time**, not arrival time, so late events land correctly.
