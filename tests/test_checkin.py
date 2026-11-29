"""Tests for QR token helpers and check-in endpoint guards."""

from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch

import pytest
from fastapi import HTTPException

from services.qr_service import generate_token, verify_token


# ---------------------------------------------------------------------------
# Existing token helper tests
# ---------------------------------------------------------------------------

def test_qr_token_roundtrip():
    secret = "test-secret"
    token = generate_token("booking-123", secret)
    assert verify_token(token, secret) == "booking-123"


def test_qr_token_rejects_tampered_secret_or_token():
    token = generate_token("booking-123", "test-secret")
    assert verify_token(token, "wrong-secret") is None
    assert verify_token(token + "x", "test-secret") is None
    assert verify_token("malformed", "test-secret") is None


# ---------------------------------------------------------------------------
# Check-in guard tests (via checkin route helpers, mocking Supabase)
# ---------------------------------------------------------------------------

def _make_time_range(start: datetime, end: datetime) -> str:
    return f"[{start.isoformat()},{end.isoformat()})"


def _make_booking(*, checked_in_at=None, status="confirmed", start_offset_min=-5, end_offset_min=55):
    now = datetime.now(timezone.utc)
    start = now + timedelta(minutes=start_offset_min)
    end = now + timedelta(minutes=end_offset_min)
    return {
        "id": "booking-uuid-1",
        "spot_id": "spot-uuid-1",
        "driver_id": "driver-uuid-1",
        "plate_number": "XYZ999",
        "time_range": _make_time_range(start, end),
        "status": status,
        "checked_in_at": checked_in_at,
        "qr_token": "tok-abc",
    }


def _make_spot(owner_id="owner-uuid-1"):
    return {"id": "spot-uuid-1", "owner_id": owner_id, "title": "Spot A", "address": "1 Main St"}


def test_verify_route_does_not_block_future_booking():
    """GET /verify/{token} returns 200 with can_check_in=False for future booking."""
    from routes.checkin import verify_token_route

    # Future booking: 2 days ahead
    future_start = datetime.now(timezone.utc) + timedelta(days=2)
    future_end = future_start + timedelta(hours=2)
    booking = {
        "id": "booking-uuid-future",
        "spot_id": "spot-uuid-1",
        "driver_id": "driver-uuid-1",
        "plate_number": "FUTURE-1",
        "time_range": _make_time_range(future_start, future_end),
        "status": "confirmed",
        "checked_in_at": None,
        "qr_token": "tok-future",
    }
    spot = _make_spot()

    with patch("routes.checkin._load_booking_and_spot", return_value=(booking, spot)):
        data = verify_token_route("tok-future")
        assert data["spot_title"] == "Spot A"
        assert data["address"] == "1 Main St"
        assert data["plate_number"] == "FUTURE-1"
        assert data["status"] == "confirmed"
        assert data["can_check_in"] is False
        assert "Check-in opens at" in data["message"]


def test_checkin_guards_outside_time_raises_403():
    """POST /verify/{token}/checkin guards raise 403 Outside booked time when current time is outside window."""
    from routes.checkin import _run_checkin_guards

    # Future booking
    future_start = datetime.now(timezone.utc) + timedelta(days=1)
    future_end = future_start + timedelta(hours=1)
    booking = _make_booking(start_offset_min=60, end_offset_min=120)

    with pytest.raises(HTTPException) as exc:
        _run_checkin_guards(booking)
    assert exc.value.status_code == 403
    assert exc.value.detail == "Outside booked time"


def test_checkin_succeeds_then_409_on_second():
    """First check-in succeeds; second returns 409 'Already used'."""
    from routes.checkin import _load_booking_and_spot, _run_checkin_guards

    booking = _make_booking()
    spot = _make_spot()

    with patch("routes.checkin.get_supabase") as mock_get_sb:
        # --- First check-in ---
        sb1 = MagicMock()
        call_seq = [booking, spot]
        call_idx = {"i": 0}

        def _select_side(*args, **kwargs):
            m = MagicMock()
            item = call_seq[call_idx["i"]]
            call_idx["i"] += 1
            m.eq.return_value.limit.return_value.execute.return_value = MagicMock(data=[item])
            return m

        sb1.table.return_value.select.side_effect = _select_side
        sb1.table.return_value.update.return_value.eq.return_value.execute.return_value = MagicMock()
        mock_get_sb.return_value = sb1

        b, s = _load_booking_and_spot("tok-abc")
        start_iso, end_iso = _run_checkin_guards(b)   # should not raise
        assert start_iso

        # --- Second check-in (simulate already checked-in) ---
        already_checked = {**booking, "checked_in_at": datetime.now(timezone.utc).isoformat()}
        call_idx["i"] = 0
        call_seq[0] = already_checked

        b2, _ = _load_booking_and_spot("tok-abc")
        with pytest.raises(HTTPException) as exc:
            _run_checkin_guards(b2)
        assert exc.value.status_code == 409
        assert exc.value.detail == "Already used"
