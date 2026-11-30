"""FastAPI entry point for ParkSlot."""

from fastapi import Depends, FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from routes.auth import router as auth_router
from routes.bookings import router as bookings_router
from routes.checkin import router as checkin_router
from routes.spots import router as spots_router
from services.auth import get_current_user, require_owner
from services.db import get_supabase

app = FastAPI(title="ParkSlot")

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

app.include_router(auth_router)
app.include_router(spots_router)
app.include_router(bookings_router)
app.include_router(checkin_router)


@app.get("/")
def index(request: Request):
    """Render the home page."""
    return templates.TemplateResponse(request=request, name="index.html")


@app.get("/register")
def register_page(request: Request):
    """Render the sign-up / log-in page."""
    return templates.TemplateResponse(request=request, name="register.html")


@app.get("/list-spot")
def list_spot_page(request: Request):
    """Render the spot listing page for owners."""
    return templates.TemplateResponse(request=request, name="list_spot.html")


@app.get("/search")
def search_page(request: Request):
    """Render the spot search and booking page for drivers."""
    return templates.TemplateResponse(request=request, name="search.html")


@app.get("/checkin")
def checkin_page(request: Request):
    """Render the QR check-in page for owners."""
    return templates.TemplateResponse(request=request, name="checkin.html")


@app.get("/health")
def health():
    """Health check endpoint."""
    return {"status": "ok"}


@app.get("/db-check")
def db_check():
    """Temporary test route to verify Supabase connectivity."""
    result = get_supabase().table("users").select("id").limit(1).execute()
    return {"rows": result.data}


@app.get("/me")
def me(current_user: dict = Depends(get_current_user)):
    """Temporary test route returning the authenticated user."""
    return {k: v for k, v in current_user.items() if k != "password_hash"}


@app.get("/owner-only")
def owner_only(current_user: dict = Depends(require_owner)):
    """Temporary test route restricted to owners."""
    return {
        "ok": True,
        "user": {k: v for k, v in current_user.items() if k != "password_hash"},
    }
