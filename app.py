"""FastAPI entry point for ParkSlot."""

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

import config
from routes.auth import router as auth_router
from routes.bookings import router as bookings_router
from routes.checkin import router as checkin_router
from routes.spots import router as spots_router

app = FastAPI(title="ParkSlot")

BASE_DIR = Path(__file__).resolve().parent

app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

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
