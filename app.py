"""FastAPI entry point for ParkSlot."""

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from routes.auth import router as auth_router
from routes.bookings import router as bookings_router
from routes.checkin import router as checkin_router
from routes.spots import router as spots_router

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
    return templates.TemplateResponse(request=request, name="base.html")


@app.get("/health")
def health():
    """Health check endpoint."""
    return {"status": "ok"}
