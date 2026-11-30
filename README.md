ParkSlot

Share your free parking slot with nearby drivers.

ParkSlot is a web app where people with a spare parking spot can list the times it's free, and nearby drivers can find and book those times. Each booking gets a QR code, which the owner scans at the gate to check the driver in.

Built for the Problem to Product Hackathon (GDG on Campus COMSATS Lahore), Theme 01: Smart Society & Civic Innovation.

The problem

Drivers in busy Karachi office areas often struggle to find safe parking, while some office spots sit empty during working hours. There's no simple way for the owner of a free spot to share it, or for a driver to know the time is actually available.

The solution
Owners sign up, list their spot on a map, and add the times it's free.
Drivers sign up, search by location and time, and book a free slot.
Booking blocks that time for everyone else. The database itself prevents two bookings for the same spot and time.
QR check-in: the driver gets a QR code. When the car arrives, the owner scans it, confirms the plate number, and checks the driver in. A QR code can only be used once.
Features
Sign up and log in as an owner or a driver
List a parking spot with a map location and availability times
Search for spots near a location and a time
Book a slot, with protection against double-booking
Show a QR code for each booking
Check in with a camera scanner or a typed code, owner only
Pakistan defaults: Karachi map, Pakistan time, PKR prices
Tech stack
Backend: FastAPI (Python), with Pydantic for validation
Database: Supabase (PostgreSQL), with an exclusion constraint for overlapping bookings
Auth: JWT tokens, bcrypt password hashing
Frontend: HTML, CSS, and JavaScript with Jinja2 templates
Maps: Leaflet with OpenStreetMap
QR: qrcode (Python) to generate, html5-qrcode (browser) to scan
Testing: pytest and FastAPI's TestClient
Hosting: Render
Project structure
parkslot/
├── app.py              # FastAPI entry point and page routes
├── config.py           # Settings loaded from .env
├── schema.sql          # Supabase tables and the booking overlap rule
├── requirements.txt
├── .env.example        # Variable names only, no real values
├── routes/             # auth, spots, bookings, checkin
├── services/           # database client, auth helpers, geo, booking, QR
├── templates/          # HTML pages
├── static/
│   ├── css/style.css
│   └── js/             # auth.js, register.js, list_spot.js, search.js, checkin.js
└── tests/              # booking, check-in, and auth tests
How it works

Owner: sign up as "I have a spot" → list spot on map → add availability windows → check in drivers at the gate.

Driver: sign up as "I'm looking for parking" → search by location and time → book → show the QR code at the gate.

Booking rules: a booking must fit inside an availability window, and two confirmed bookings can't overlap for the same spot.

Setup

1. Clone and create a virtual environment

bash
git clone https://github.com/YOUR_USERNAME/parkslot.git
cd parkslot
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

2. Create a Supabase project at supabase.com. Open the SQL Editor, paste the contents of schema.sql, and run it.

3. Create a .env file in the project root, based on .env.example:

SUPABASE_URL=https://your-project.supabase.co
SUPABASE_SERVICE_ROLE_KEY=your-secret-key
JWT_SECRET=a-long-random-string

Never commit .env to GitHub.

4. Run the app

bash
uvicorn app:app --reload

Open http://127.0.0.1:8000.

5. Run the tests

bash
pytest
Demo login

Create these accounts through the sign-up page, then use them to test:

Owner: owner.test@example.com / Test@1234
Driver: ali.raza.test@example.com / Test@1234
Known limitations (MVP)
Payments are not included. Bookings are free for the demo.
Only the spot owner can check in a car. A separate attendant role is planned.
Checkout is not included. Early departures don't release unused time yet.
Distance is straight-line, not road distance.
Owners who delete availability that already has bookings are not blocked yet.
Notifications (email, SMS) are not included.
Planned features
Separate attendant login for guards, limited to check-in
Early checkout that releases unused time to other drivers
Payments through JazzCash, Easypaisa, or a bank gateway
Email and SMS reminders
HttpOnly cookie login for stronger security
Road-based distance and travel time