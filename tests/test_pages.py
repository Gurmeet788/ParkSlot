"""Tests for page rendering and template loading."""

from fastapi.testclient import TestClient

from app import app

client = TestClient(app)


def test_home_page_renders():
    res = client.get("/")
    assert res.status_code == 200
    assert "ParkSlot" in res.text


def test_register_page_renders():
    res = client.get("/register")
    assert res.status_code == 200
    assert "Create your account" in res.text


def test_list_spot_page_renders():
    res = client.get("/list-spot")
    assert res.status_code == 200
    assert "List a Parking Spot" in res.text


def test_search_page_renders():
    res = client.get("/search")
    assert res.status_code == 200
    assert "Find &amp; Book a Parking Spot" in res.text or "Find & Book a Parking Spot" in res.text


def test_checkin_page_renders():
    res = client.get("/checkin")
    assert res.status_code == 200
    assert "Owner QR Check-In" in res.text


def test_health_endpoint():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}
