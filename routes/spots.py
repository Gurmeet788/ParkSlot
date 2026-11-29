"""Owner routes for listing parking spots and managing availability."""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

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
