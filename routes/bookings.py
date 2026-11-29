"""Driver routes for searching nearby spots and creating bookings."""

from datetime import datetime

from fastapi import APIRouter, HTTPException, Query, status

from services.db import get_supabase
from services.geo import haversine_km

router = APIRouter(tags=["bookings"])


@router.get("/spots/search")
def search_spots(
    start: datetime,
    end: datetime,
    lat: float = Query(..., ge=-90, le=90),
    lng: float = Query(..., ge=-180, le=180),
    radius_km: float = Query(5.0, gt=0),
):
    """Search available parking spots covering [start, end] within radius_km."""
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


@router.post("/bookings")
def create_booking():
    """Create a booking for a parking spot."""
    return {"message": "Booking creation stub"}
