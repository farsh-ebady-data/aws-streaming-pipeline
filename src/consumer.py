"""Kinesis -> S3 Lambda consumer with quarantine path.

Idempotent: S3 key derives from event_id, so redelivery is harmless.
"""
import base64
import json
import os

import boto3

from schema import validate

s3 = boto3.client("s3")
RAW_BUCKET = os.environ["RAW_BUCKET"]
QUARANTINE_BUCKET = os.environ["QUARANTINE_BUCKET"]


def _partition_key(event) -> str:
    ts = event.event_ts
    return (f"raw/dt={ts:%Y-%m-%d}/hr={ts:%H}/"
            f"{event.event_id}.json")


def handler(event, context):
    ok = bad = 0
    for record in event["Records"]:
        payload = base64.b64decode(record["kinesis"]["data"])
        try:
            raw = json.loads(payload)
        except json.JSONDecodeError:
            raw, error = {}, "invalid json"
        else:
            parsed, error = validate(raw)
        if error:
            s3.put_object(
                Bucket=QUARANTINE_BUCKET,
                Key=f"quarantine/{record['eventID']}.json",
                Body=json.dumps({"error": error, "payload": raw}).encode(),
            )
            bad += 1
            continue
        s3.put_object(
            Bucket=RAW_BUCKET,
            Key=_partition_key(parsed),
            Body=json.dumps(raw).encode(),
        )
        ok += 1
    return {"processed": ok, "quarantined": bad}
