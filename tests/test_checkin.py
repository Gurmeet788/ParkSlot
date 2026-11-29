"""Tests for QR token helpers and check-in / verification endpoints."""

from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from app import app
from services.auth import require_owner
from services.qr_service import generate_token, verify_token


def test_qr_token_roundtrip():
    secret = "test-secret"
    token = generate_token("booking-123", secret)
    assert verify_token(token, secret) == "booking-123"


def test_qr_token_rejects_tampered_secret_or_token():
    token = generate_token("booking-123", "test-secret")
    assert verify_token(token, "wrong-secret") is None
    assert verify_token(token + "x", "test-secret") is None
    assert verify_token("malformed", "test-secret") is None


def _make_time_range(start: datetime, end: datetime) -> str:
    return f"[{start.isoformat()},{end.isoformat()})"


def _make_booking(*, checked_in_at=None, status="confirmed", start=None, end=None):
    now = datetime.now(timezone.utc)
    start = start or (now - timedelta(minutes=15))
    end = end or (now + timedelta(minutes=45))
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
    return {
        "id": "spot-uuid-1",
        "owner_id": owner_id,
        "title": "Spot A",
        "address": "1 Main St",
    }


def _make_supabase_mock(bookings_by_token: dict, spots_by_id: dict):
    """Build a stateful mock Supabase client for bookings and spots."""
    sb = MagicMock()

    def table_side_effect(name: str):
        tbl = MagicMock()

        def select_side_effect(*args, **kwargs):
            sel = MagicMock()

            def eq_side_effect(col, val):
                eq_chain = MagicMock()

                def execute_select():
                    if name == "bookings" and col == "qr_token":
                        row = bookings_by_token.get(val)
                        return MagicMock(data=[dict(row)] if row else [])
                    if name == "spots" and col == "id":
                        row = spots_by_id.get(val)
                        return MagicMock(data=[dict(row)] if row else [])
                    return MagicMock(data=[])

                eq_chain.limit.return_value.execute.side_effect = execute_select
                return eq_chain

            sel.eq.side_effect = eq_side_effect
            return sel

        def update_side_effect(values: dict):
            upd = MagicMock()

            def eq_update(col, val):
                eq_chain = MagicMock()

                def execute_update():
                    if name == "bookings" and col == "id":
                        for b in bookings_by_token.values():
                            if b["id"] == val:
                                b.update(values)
                    return MagicMock(data=[])

                eq_chain.execute.side_effect = execute_update
                return eq_chain

            upd.eq.side_effect = eq_update
            return upd

        tbl.select.side_effect = select_side_effect
        tbl.update.side_effect = update_side_effect
        return tbl

    sb.table.side_effect = table_side_effect
    return sb


def test_checkin_succeeds_then_409_on_second():
    """Check in once successfully; second attempt returns 409 'Already checked in'."""
    booking = _make_booking()
    spot = _make_spot(owner_id="owner-uuid-1")
    sb = _make_supabase_mock({"tok-abc": booking}, {"spot-uuid-1": spot})

    app.dependency_overrides[require_owner] = lambda: {"id": "owner-uuid-1", "role": "owner"}
    try:
        client = TestClient(app)
        with patch("routes.checkin.get_supabase", return_value=sb):
            r1 = client.post("/verify/tok-abc/checkin")
            assert r1.status_code == 200
            assert r1.json() == {"message": "Checked in"}

            r2 = client.post("/verify/tok-abc/checkin")
            assert r2.status_code == 409
            assert r2.json()["detail"] == "Already checked in"
    finally:
        app.dependency_overrides.clear()


def test_checkin_wrong_owner_returns_403():
    """A different owner trying to check in gets 403 'Not the owner of this spot'."""
    booking = _make_booking()
    spot = _make_spot(owner_id="owner-uuid-1")
    sb = _make_supabase_mock({"tok-abc": booking}, {"spot-uuid-1": spot})

    app.dependency_overrides[require_owner] = lambda: {"id": "other-owner-999", "role": "owner"}
    try:
        client = TestClient(app)
        with patch("routes.checkin.get_supabase", return_value=sb):
            res = client.post("/verify/tok-abc/checkin")
            assert res.status_code == 403
            assert res.json()["detail"] == "Not the owner of this spot"
    finally:
        app.dependency_overrides.clear()


def test_verify_unknown_token_returns_404():
    """Lookup with an unknown token returns 404."""
    sb = _make_supabase_mock({}, {})
    client = TestClient(app)
    with patch("routes.checkin.get_supabase", return_value=sb):
        res = client.get("/verify/nonexistent-token")
        assert res.status_code == 404


def test_verify_december_booking_returns_200_can_check_in_false():
    """Lookup of a future December booking returns 200 with can_check_in=false, not 403."""
    dec_start = datetime(2026, 12, 15, 10, 0, tzinfo=timezone.utc)
    dec_end = datetime(2026, 12, 15, 12, 0, tzinfo=timezone.utc)
    booking = _make_booking(start=dec_start, end=dec_end)
    booking["qr_token"] = "tok-dec"
    spot = _make_spot()
    sb = _make_supabase_mock({"tok-dec": booking}, {"spot-uuid-1": spot})

    client = TestClient(app)
    with patch("routes.checkin.get_supabase", return_value=sb):
        res = client.get("/verify/tok-dec")
        assert res.status_code == 200
        body = res.json()
        assert body["can_check_in"] is False
        assert body["spot_title"] == "Spot A"
        assert "Check-in opens at" in body["message"]
