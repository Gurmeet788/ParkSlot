"""Booking service: creation, overlap checks, and status transitions."""

from datetime import datetime
import secrets

from fastapi import HTTPException, status

from services.db import get_supabase


ACTIVE_STATUSES = {"confirmed", "checked_in"}
ALLOWED_TRANSITIONS = {
    "confirmed": {"checked_in", "cancelled"},
    "checked_in": {"completed"},
    "completed": set(),
    "cancelled": set(),
}


def intervals_overlap(
    start_a: datetime,
    end_a: datetime,
    start_b: datetime,
    end_b: datetime,
) -> bool:
    """Return True if half-open intervals [start_a, end_a) and [start_b, end_b) overlap."""
    if end_a <= start_a or end_b <= start_b:
        raise ValueError("End time must be after start time.")
    return start_a < end_b and start_b < end_a


def can_transition(current_status: str, target_status: str) -> bool:
    """Return True if booking status transition is valid."""
    return target_status in ALLOWED_TRANSITIONS.get(current_status, set())


def create_booking(
    spot_id: str,
    driver_id: str,
    start: datetime,
    end: datetime,
    plate_number: str,
) -> dict:
    """Create a confirmed booking, enforcing availability and overlap constraints.

    Raises:
        HTTPException 422: Requested time is outside all availability windows.
        HTTPException 409: The slot is already taken (DB overlap constraint).
        HTTPException 500: Unexpected insert failure.
    """
    sb = get_supabase()

    # Check availability: at least one window must fully cover [start, end)
    avail_res = (
        sb.table("availability")
        .select("id")
        .eq("spot_id", spot_id)
        .lte("starts_at", start.isoformat())
        .gte("ends_at", end.isoformat())
        .limit(1)
        .execute()
    )
    if not avail_res.data:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Outside available hours",
        )

    qr_token = secrets.token_urlsafe(32)
    # PostgreSQL tstzrange: '[start, end)' — inclusive lower, exclusive upper
    time_range = f"[{start.isoformat()},{end.isoformat()})"

    try:
        created = (
            sb.table("bookings")
            .insert(
                {
                    "spot_id": spot_id,
                    "driver_id": driver_id,
                    "plate_number": plate_number,
                    "time_range": time_range,
                    "status": "confirmed",
                    "qr_token": qr_token,
                }
            )
            .execute()
        )
    except Exception as exc:
        # Supabase / postgrest raises an APIError whose message contains the
        # PostgreSQL error code for exclusion-constraint violations (23P01).
        msg = str(exc).lower()
        if "23p01" in msg or "conflicting key" in msg or "exclusion" in msg or "overlap" in msg:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Slot already taken",
            ) from exc
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create booking",
        ) from exc

    if not created.data:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create booking",
        )
    return created.data[0]
