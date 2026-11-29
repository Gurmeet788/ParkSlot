"""Tests for booking overlap checks, status transitions, and duplicate-slot rejection."""

from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

import pytest
from fastapi import HTTPException

from services.booking_service import can_transition, create_booking, intervals_overlap


def test_overlapping_intervals_detected():
    t1 = datetime(2026, 11, 28, 10, 0, tzinfo=timezone.utc)
    t2 = datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)
    t3 = datetime(2026, 11, 28, 11, 0, tzinfo=timezone.utc)
    t4 = datetime(2026, 11, 28, 13, 0, tzinfo=timezone.utc)
    assert intervals_overlap(t1, t2, t3, t4) is True


def test_adjacent_intervals_do_not_overlap():
    t1 = datetime(2026, 11, 28, 10, 0, tzinfo=timezone.utc)
    t2 = datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)
    t3 = datetime(2026, 11, 28, 14, 0, tzinfo=timezone.utc)
    assert intervals_overlap(t1, t2, t2, t3) is False


def test_invalid_interval_raises():
    t1 = datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)
    t2 = datetime(2026, 11, 28, 10, 0, tzinfo=timezone.utc)
    with pytest.raises(ValueError):
        intervals_overlap(t1, t2, t1, t1)


def test_booking_status_transitions():
    assert can_transition("confirmed", "checked_in") is True
    assert can_transition("confirmed", "cancelled") is True
    assert can_transition("cancelled", "checked_in") is False


def _make_supabase_mock(avail_data, first_insert_data, second_raises=None):
    """Build a mock Supabase client for two sequential insert calls."""
    mock_sb = MagicMock()

    # Availability check always returns a covering window
    avail_chain = MagicMock()
    avail_chain.execute.return_value = MagicMock(data=avail_data)
    mock_sb.table.return_value.select.return_value.eq.return_value.lte.return_value.gte.return_value.limit.return_value = avail_chain

    # First insert succeeds
    first_insert_chain = MagicMock()
    first_insert_chain.execute.return_value = MagicMock(data=first_insert_data)

    # Second insert raises to simulate overlap constraint
    second_insert_chain = MagicMock()
    if second_raises:
        second_insert_chain.execute.side_effect = second_raises
    else:
        second_insert_chain.execute.return_value = MagicMock(data=first_insert_data)

    mock_sb.table.return_value.insert.return_value.execute.side_effect = [
        first_insert_chain.execute.return_value,
        second_insert_chain.execute.side_effect or second_insert_chain.execute.return_value,
    ]
    return mock_sb


def test_duplicate_slot_raises_409():
    """Booking the same slot twice should raise HTTP 409 on the second attempt."""
    start = datetime(2026, 11, 29, 10, 0, tzinfo=timezone.utc)
    end = datetime(2026, 11, 29, 12, 0, tzinfo=timezone.utc)
    spot_id = "spot-uuid-123"
    driver_id = "driver-uuid-456"

    booking_row = {
        "id": "booking-uuid-1",
        "spot_id": spot_id,
        "driver_id": driver_id,
        "plate_number": "ABC123",
        "time_range": f"[{start.isoformat()},{end.isoformat()})",
        "status": "confirmed",
        "qr_token": "token-abc",
    }

    mock_sb = MagicMock()

    # Availability query always succeeds
    avail_result = MagicMock(data=[{"id": "avail-1"}])
    (
        mock_sb.table.return_value
        .select.return_value
        .eq.return_value
        .lte.return_value
        .gte.return_value
        .limit.return_value
        .execute.return_value
    ) = avail_result

    insert_results = [
        MagicMock(data=[booking_row]),                        # first call: success
        Exception("23P01 exclusion constraint violated"),     # second call: overlap
    ]

    def _insert_side_effect(*args, **kwargs):
        chain = MagicMock()
        result = insert_results.pop(0)
        if isinstance(result, Exception):
            chain.execute.side_effect = result
        else:
            chain.execute.return_value = result
        return chain

    mock_sb.table.return_value.insert.side_effect = _insert_side_effect

    with patch("services.booking_service.get_supabase", return_value=mock_sb):
        # First booking succeeds
        booking = create_booking(spot_id, driver_id, start, end, "ABC123")
        assert booking["status"] == "confirmed"

        # Second booking on the same slot should raise 409
        with pytest.raises(HTTPException) as exc_info:
            create_booking(spot_id, driver_id, start, end, "ABC123")
        assert exc_info.value.status_code == 409
        assert exc_info.value.detail == "Slot already taken"
