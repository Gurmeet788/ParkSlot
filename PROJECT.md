# ParkSlot — Project Specification

## Features
- **Auth**: Sign up / sign in for drivers and spot owners.
- **Spot Listings (Owners)**: Create, edit, and toggle availability of parking spots with coordinates and hourly rate.
- **Search & Book (Drivers)**: Find nearby spots by distance (`services/geo.py`), check availability, and create non-overlapping bookings.
- **QR Check-In**: Generate signed check-in tokens (`services/qr_service.py`) and verify arrivals (`routes/checkin.py`).

## Screens
- Home / Search (`bookings`)
- Owner Dashboard & Spot Form (`spots`)
- Booking Confirmation & QR Pass (`bookings` / `checkin`)
- Check-In Scanner / Verification (`checkin`)
- Auth (`auth`)

## Data Model
- `profiles`: user id, email, full_name, role (`driver`, `owner`, `admin`)
- `spots`: id, owner_id, title, address, latitude, longitude, hourly_rate, is_active
- `bookings`: id, spot_id, driver_id, start_time, end_time, status, qr_token, checked_in_at
