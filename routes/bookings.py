"""Driver routes for searching nearby spots and creating bookings."""

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel, model_validator

from services.auth import get_current_user
from services.booking_service import create_booking as svc_create_booking
from services.db import get_supabase
from services.geo import haversine_km
from services.qr_service import make_qr_png

router = APIRouter(tags=["bookings"])


class CreateBookingRequest(BaseModel):
    """Input payload for creating a booking."""

    spot_id: str
    start: datetime
    end: datetime
    plate_number: str

    @model_validator(mode="after")
    def validate_range(self):
        if (self.start.tzinfo is None) != (self.end.tzinfo is None):
            raise ValueError("start and end must both include or omit timezone")
        if self.end <= self.start:
            raise ValueError("end must be after start")
        return self


@router.get("/spots/search")
def search_spots(
    start: datetime,
    end: datetime,
    lat: float = Query(..., ge=-90, le=90),
    lng: float = Query(..., ge=-180, le=180),
    radius_km: float = Query(5.0, gt=0),
):
    """Search available parking spots covering [start, end] within radius_km."""
    if not (23.5 <= lat <= 37.1 and 60.8 <= lng <= 77.9):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Search is available in Pakistan only",
        )
    if (start.tzinfo is None) != (end.tzinfo is None):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="start and end must both include or omit timezone",
        )
    if end <= start:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="end must be after start",
        )

    sb = get_supabase()
    avail_res = (
        sb.table("availability")
        .select("spot_id")
        .lte("starts_at", start.isoformat())
        .gte("ends_at", end.isoformat())
        .execute()
    )
    spot_ids = list({row["spot_id"] for row in (avail_res.data or [])})
    if not spot_ids:
        return {"spots": []}

    spots_res = (
        sb.table("spots")
        .select("id, owner_id, title, address, lat, lng, price_per_hour, created_at")
        .in_("id", spot_ids)
        .execute()
    )

    matches = []
    for spot in spots_res.data or []:
        dist = haversine_km(lat, lng, spot["lat"], spot["lng"])
        if dist <= radius_km:
            matches.append({**spot, "distance_km": round(dist, 3)})

    matches.sort(key=lambda s: s["distance_km"])
    return {"spots": matches}


@router.post("/bookings", status_code=status.HTTP_201_CREATED)
def create_booking(
    payload: CreateBookingRequest,
    current_user: dict = Depends(get_current_user),
):
    """Create a confirmed booking for any logged-in user."""
    return svc_create_booking(
        spot_id=payload.spot_id,
        driver_id=current_user["id"],
        start=payload.start,
        end=payload.end,
        plate_number=payload.plate_number,
    )


@router.get("/bookings/{booking_id}/qr")
def get_booking_qr(
    booking_id: str,
    current_user: dict = Depends(get_current_user),
):
    """Return a QR code PNG for a booking the caller owns or is the spot owner of."""
    sb = get_supabase()

    booking_res = (
        sb.table("bookings")
        .select("id, driver_id, spot_id, qr_token")
        .eq("id", booking_id)
        .limit(1)
        .execute()
    )
    if not booking_res.data:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found")

    booking = booking_res.data[0]
    user_id = str(current_user["id"])

    # Driver can always access their own booking
    is_driver = str(booking["driver_id"]) == user_id

    # Owner of the spot can also access
    is_spot_owner = False
    if not is_driver:
        spot_res = (
            sb.table("spots")
            .select("owner_id")
            .eq("id", booking["spot_id"])
            .limit(1)
            .execute()
        )
        if spot_res.data and str(spot_res.data[0]["owner_id"]) == user_id:
            is_spot_owner = True

    if not is_driver and not is_spot_owner:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    png_bytes = make_qr_png(booking["qr_token"])
    return Response(content=png_bytes, media_type="image/png")
