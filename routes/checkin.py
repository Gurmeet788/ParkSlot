"""QR verification and check-in routes."""

from datetime import datetime, timezone
import re as _re

from fastapi import APIRouter, Depends, HTTPException, status

from services.auth import require_owner
from services.db import get_supabase

router = APIRouter(tags=["checkin"])


def _load_booking_and_spot(token: str) -> tuple[dict, dict]:
    """Load booking by qr_token and its associated spot. Raise 404 if not found."""
    sb = get_supabase()
    booking_res = (
        sb.table("bookings")
        .select("id, spot_id, driver_id, plate_number, time_range, status, checked_in_at, qr_token")
        .eq("qr_token", token)
        .limit(1)
        .execute()
    )
    if not booking_res.data:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found")

    booking = booking_res.data[0]

    spot_res = (
        sb.table("spots")
        .select("id, owner_id, title, address")
        .eq("id", booking["spot_id"])
        .limit(1)
        .execute()
    )
    if not spot_res.data:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Spot not found")

    return booking, spot_res.data[0]


def _parse_time_range(time_range_str: str) -> tuple[datetime, datetime, str, str]:
    """Parse PostgreSQL tstzrange string into datetime objects and normalized ISO strings."""
    inner = time_range_str.strip("[]()")
    if '"' in inner:
        parts = inner.split('","')
        start_raw = parts[0].strip('"')
        end_raw = parts[1].strip('"')
    else:
        parts = inner.split(",", 1)
        start_raw, end_raw = parts[0].strip(), parts[1].strip()

    def _normalise(ts: str) -> str:
        ts = ts.replace(" ", "T")
        ts = _re.sub(r"([+-]\d{2})$", r"\1:00", ts)
        return ts

    start_iso = _normalise(start_raw)
    end_iso = _normalise(end_raw)
    start_dt = datetime.fromisoformat(start_iso)
    end_dt = datetime.fromisoformat(end_iso)
    return start_dt, end_dt, start_iso, end_iso


def _run_checkin_guards(booking: dict) -> tuple[str, str]:
    """Guards for executing check-in: status, already checked-in, and time window."""
    if booking["status"] != "confirmed":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Booking cancelled")

    if booking.get("checked_in_at"):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Already checked in")

    start_dt, end_dt, start_iso, end_iso = _parse_time_range(booking["time_range"])

    now = datetime.now(timezone.utc)
    if not (start_dt <= now < end_dt):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Outside booked time")

    return start_iso, end_iso


@router.get("/verify/{token}")
def verify_token_route(token: str):
    """Verify a QR token without modifying any data and without blocking outside the time window."""
    booking, spot = _load_booking_and_spot(token)
    start_dt, end_dt, start_iso, end_iso = _parse_time_range(booking["time_range"])

    now = datetime.now(timezone.utc)
    is_confirmed = booking.get("status") == "confirmed"
    is_checked_in = bool(booking.get("checked_in_at"))
    in_window = start_dt <= now < end_dt

    can_check_in = is_confirmed and (not is_checked_in) and in_window

    if not is_confirmed:
        message = "Booking cancelled"
    elif is_checked_in:
        message = "Already checked in"
    elif now < start_dt:
        message = f"Check-in opens at {start_iso}"
    elif now >= end_dt:
        message = "Booking has ended"
    else:
        message = "Ready to check in"

    return {
        "spot_title": spot["title"],
        "address": spot["address"],
        "starts_at": start_iso,
        "ends_at": end_iso,
        "plate_number": booking["plate_number"],
        "status": booking["status"],
        "can_check_in": can_check_in,
        "message": message,
    }


@router.post("/verify/{token}/checkin")
def checkin_route(
    token: str,
    current_user: dict = Depends(require_owner),
):
    """Verify a QR token and record check-in. Owner of the spot only."""
    booking, spot = _load_booking_and_spot(token)

    if str(spot["owner_id"]) != str(current_user["id"]):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not the owner of this spot")

    _run_checkin_guards(booking)

    now_iso = datetime.now(timezone.utc).isoformat()
    get_supabase().table("bookings").update({"checked_in_at": now_iso}).eq("id", booking["id"]).execute()

    return {"message": "Checked in"}
