import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "src"))

from schema import validate


def test_valid_event():
    event, err = validate({
        "event_id": "e1", "customer_id": "c1", "event_type": "api_call",
        "event_ts": "2026-01-01T10:00:00Z", "quantity": 3})
    assert err is None and event.quantity == 3


def test_missing_field_quarantined():
    event, err = validate({"event_id": "e1"})
    assert event is None and "missing field" in err


def test_negative_quantity_rejected():
    event, err = validate({
        "event_id": "e1", "customer_id": "c1", "event_type": "api_call",
        "event_ts": "2026-01-01T10:00:00Z", "quantity": -1})
    assert event is None
