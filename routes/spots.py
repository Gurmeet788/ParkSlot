"""Owner routes for listing parking spots and managing availability."""

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, model_validator

from services.auth import require_owner
from services.db import get_supabase

router = APIRouter(prefix="/spots", tags=["spots"])


class CreateSpotRequest(BaseModel):
    """Input payload for creating a parking spot."""

    title: str = Field(..., min_length=1)
    address: str = Field(..., min_length=1)
    lat: float = Field(..., ge=-90, le=90)
    lng: float = Field(..., ge=-180, le=180)
    price_per_hour: float = Field(..., ge=0)


class CreateAvailabilityRequest(BaseModel):
    """Input payload for adding an availability window to a spot."""

    starts_at: datetime
    ends_at: datetime

    @model_validator(mode="after")
    def validate_range(self):
        if (self.starts_at.tzinfo is None) != (self.ends_at.tzinfo is None):
            raise ValueError("starts_at and ends_at must both include or omit timezone")
        if self.ends_at <= self.starts_at:
            raise ValueError("ends_at must be after starts_at")
        return self


@router.get("/")
def list_spots():
    """List parking spots."""
    return {"spots": []}


@router.post("", status_code=status.HTTP_201_CREATED)
def create_spot(
    payload: CreateSpotRequest,
    current_user: dict = Depends(require_owner),
):
    """Create a new parking spot listing."""
    created = (
        get_supabase()
        .table("spots")
        .insert(
            {
                "owner_id": current_user["id"],
                "title": payload.title.strip(),
                "address": payload.address.strip(),
                "lat": payload.lat,
                "lng": payload.lng,
                "price_per_hour": payload.price_per_hour,
            }
        )
        .execute()
    )
    if not created.data:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create spot",
        )
    return created.data[0]


@router.post("/{spot_id}/availability", status_code=status.HTTP_201_CREATED)
def add_availability(
    spot_id: str,
    payload: CreateAvailabilityRequest,
    current_user: dict = Depends(require_owner),
):
    """Add an availability window for an owner's parking spot."""
    sb = get_supabase()
    spot_res = (
        sb.table("spots")
        .select("id, owner_id")
        .eq("id", spot_id)
        .limit(1)
        .execute()
    )
    if not spot_res.data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Spot not found",
        )
    if str(spot_res.data[0]["owner_id"]) != str(current_user["id"]):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to modify this spot",
        )

    created = (
        sb.table("availability")
        .insert(
            {
                "spot_id": spot_id,
                "starts_at": payload.starts_at.isoformat(),
                "ends_at": payload.ends_at.isoformat(),
            }
        )
        .execute()
    )
    if not created.data:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create availability",
        )
    return created.data[0]
