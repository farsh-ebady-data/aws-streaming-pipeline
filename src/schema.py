"""Event contract. Validation failures are data, not exceptions to hide."""
from dataclasses import dataclass
from datetime import datetime


@dataclass
class UsageEvent:
    event_id: str
    customer_id: str
    event_type: str
    event_ts: datetime
    quantity: float


def validate(raw: dict) -> tuple[UsageEvent | None, str | None]:
    """Return (event, None) or (None, error_reason)."""
    for field in ("event_id", "customer_id", "event_type", "event_ts", "quantity"):
        if raw.get(field) in (None, ""):
            return None, f"missing field: {field}"
    try:
        ts = datetime.fromisoformat(str(raw["event_ts"]).replace("Z", "+00:00"))
        qty = float(raw["quantity"])
    except (ValueError, TypeError) as exc:
        return None, f"bad type: {exc}"
    if qty < 0:
        return None, "negative quantity"
    return UsageEvent(str(raw["event_id"]), str(raw["customer_id"]),
                      str(raw["event_type"]), ts, qty), None
