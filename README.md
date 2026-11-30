🚗 ParkSlot

Share your free parking spot. Help nearby drivers find a place to park.

<p align="center">
  <a href="https://parkslot-e11j.onrender.com/">
    <img src="https://img.shields.io/badge/Live-Demo-brightgreen?style=for-the-badge" alt="Live Demo">
  </a>
  <a href="https://github.com/Gurmeet788/ParkSlot">
    <img src="https://img.shields.io/badge/GitHub-Repository-black?style=for-the-badge&logo=github" alt="GitHub Repository">
  </a>
</p>ParkSlot is a location-based parking-sharing web application that connects people with unused parking spaces to drivers looking for convenient and safe parking. Spot owners can list their parking spaces and available time slots, while drivers can search, book, and verify their reservations using QR codes.

🌐 Live Application: https://parkslot-e11j.onrender.com/

💻 GitHub Repository: https://github.com/Gurmeet788/ParkSlot

Built for the Problem to Product Hackathon organized by GDG on Campus COMSATS Lahore.

Theme 01: Smart Society & Civic Innovation

---

📌 The Problem

Finding safe and available parking in busy office areas of Karachi can be frustrating. Drivers often waste time searching for parking, while many privately owned parking spaces remain unused during working hours.

There is no simple way for parking owners to share their available spaces or for drivers to know whether a parking spot is genuinely available at a particular time.

💡 The Solution

ParkSlot creates a shared parking ecosystem where parking owners can make their unused spaces available to nearby drivers.

- For Owners: Register, list your parking spot on a map, and define available time slots.
- For Drivers: Search for nearby parking spaces, check availability, and book a suitable time.
- For Both: Get a reliable booking process with QR-based verification at the parking entrance.

ParkSlot helps utilize existing parking resources more efficiently while reducing the time drivers spend searching for parking.

---

✨ Key Features

👤 User Authentication

- Separate registration for parking owners and drivers.
- Secure login using JWT authentication.
- Password hashing with bcrypt.

🅿️ Parking Spot Management

- Owners can list their parking spaces.
- Add parking locations using an interactive map.
- Define available dates and time windows.
- Manage listed parking spaces.

🔍 Smart Parking Search

- Search for available parking near a selected location.
- Filter results based on the required date and time.
- Display parking locations on an interactive map.
- Show available parking slots to drivers.

📅 Booking Management

- Drivers can book available parking slots.
- Bookings must fit entirely within an owner's availability window.
- Prevent overlapping bookings for the same parking spot.
- Database-level constraints provide protection against double-booking.

📱 QR Code Check-in

- Generate a unique QR code for every booking.
- Drivers show their QR code when arriving at the parking spot.
- Owners scan the QR code using their camera or enter the booking code manually.
- Owners confirm the vehicle's registration plate before check-in.
- Each QR code can only be used once.

🇵🇰 Pakistan-Friendly Defaults

- Default map location: Karachi, Pakistan.
- Local timezone: Pakistan Standard Time (PKT).
- Currency: Pakistani Rupee (PKR).

---

🛠️ Tech Stack

Component| Technology
Backend| Python, FastAPI
Validation| Pydantic
Database| Supabase (PostgreSQL)
Authentication| JWT, bcrypt
Frontend| HTML, CSS, JavaScript
Templates| Jinja2
Maps| Leaflet, OpenStreetMap
QR Generation| qrcode (Python)
QR Scanning| html5-qrcode
Testing| pytest, FastAPI TestClient
Hosting| Render

Database Highlights

- PostgreSQL for persistent data storage.
- Exclusion constraints to prevent overlapping bookings.
- Database-level protection against conflicting reservations.

---

⚙️ How It Works

🏠 Owner Workflow

1. Register as "I have a spot".
2. Log in to your owner account.
3. Add a parking spot and select its location on the map.
4. Define the available dates and time windows.
5. Receive parking bookings from nearby drivers.
6. Scan the driver's QR code at the entrance.
7. Confirm the vehicle registration plate and check in the driver.

🚘 Driver Workflow

1. Register as "I'm looking for parking".
2. Log in to your driver account.
3. Search for parking spots near your desired location.
4. Select a suitable date and available time.
5. Book the parking slot.
6. Receive a QR code for your booking.
7. Show the QR code to the parking owner when arriving.

🔒 Booking Rules

- A booking must fit completely inside an owner's availability window.
- Two confirmed bookings cannot overlap for the same parking spot.
- The database enforces the booking overlap restriction.
- A QR code can only be used once for check-in.
- Only the parking spot owner can currently verify and check in drivers.

---

📂 Project Structure

ParkSlot/
│
├── app.py                  # FastAPI entry point and page routes
├── config.py               # Environment-based configuration
├── schema.sql              # Database tables and booking constraints
├── requirements.txt        # Python dependencies
├── .env.example            # Environment variable template
│
├── routes/
│   ├── auth.py             # Authentication routes
│   ├── spots.py            # Parking spot routes
│   ├── bookings.py         # Booking routes
│   └── checkin.py          # QR check-in routes
│
├── services/
│   ├── database.py         # Database client
│   ├── auth.py             # Authentication helpers
│   ├── geo.py              # Location and distance utilities
│   ├── booking.py          # Booking business logic
│   └── qr.py               # QR code generation and verification
│
├── templates/              # Jinja2 HTML templates
│
├── static/
│   ├── css/
│   │   └── style.css
│   └── js/
│       ├── auth.js
│       ├── register.js
│       ├── list_spot.js
│       ├── search.js
│       └── checkin.js
│
└── tests/
    ├── test_auth.py
    ├── test_booking.py
    └── test_checkin.py

---

🚀 Getting Started

Follow these steps to run ParkSlot locally.

1. Clone the Repository

git clone https://github.com/Gurmeet788/ParkSlot.git

2. Navigate to the Project Directory

cd ParkSlot

3. Create a Virtual Environment

Windows (PowerShell):

python -m venv venv
venv\Scripts\Activate.ps1

Linux / macOS:

python -m venv venv
source venv/bin/activate

4. Install Dependencies

pip install -r requirements.txt

5. Configure Supabase

1. Create a project at "Supabase" (https://supabase.com/).
2. Open the Supabase SQL Editor.
3. Copy the contents of "schema.sql".
4. Execute the SQL script to create the required database tables and constraints.

6. Configure Environment Variables

Create a ".env" file in the project root using ".env.example" as a reference.

SUPABASE_URL=https://your-project.supabase.co
SUPABASE_SERVICE_ROLE_KEY=your-secret-key
JWT_SECRET=your-long-random-secret

Important: Never commit your ".env" file or expose your Supabase service role key in frontend code or public repositories.

7. Run the Application

uvicorn app:app --reload

Open your browser and visit:

http://127.0.0.1:8000

8. Run Tests

pytest

---

🧪 How to Test ParkSlot

You can test the complete parking-sharing workflow using two separate accounts: one as a parking owner and another as a driver.

Step 1: Register as an Owner

1. Open the "ParkSlot Live Application" (https://parkslot-e11j.onrender.com/).
2. Sign up and select "I have a spot".
3. Enter your details and create an account.
4. Log in to your owner account.
5. List a parking spot by selecting any convenient location on the map.
6. Add a suitable parking price and available date/time slots.

Step 2: Register as a Driver

1. Log out from your owner account.
2. Register again using a different email address.
3. Select "I'm looking for parking".
4. Complete registration and log in to your driver account.

Step 3: Find and Book a Parking Spot

1. Open the parking search page.
2. Search around the location where you listed your parking spot.
3. Select a date and time that matches the owner's availability.
4. Find the parking spot and book an available slot.
5. View the generated QR code for your booking.

Step 4: Test QR Check-in

1. Log out from your driver account.
2. Log back in using your owner account.
3. Open the check-in page.
4. Scan the driver's QR code or enter the booking code manually.
5. Confirm the vehicle registration plate and complete check-in.

💡 Testing Tips:

- You can use your home, office, or any convenient location as a sample parking spot.
- Remember the location and availability times so you can find the same spot using your driver account.
- Use two different email addresses for the owner and driver accounts.
- Make sure the selected booking time falls within the owner's availability.
- All bookings are free in the current MVP demo.

---

⚠️ Current Limitations (MVP)

ParkSlot is currently an MVP developed to demonstrate the core parking-sharing workflow.

The following features are not yet implemented:

- Payments: All bookings are free in the current demo.
- Attendant Access: Only the parking spot owner can check in a driver.
- Early Checkout: Unused parking time is not automatically released.
- Distance Calculation: Search uses straight-line distance rather than actual road distance.
- Availability Management: Owners are not yet prevented from deleting availability windows that contain existing bookings.
- Notifications: Email and SMS notifications are not currently supported.

---

🔮 Future Improvements

The following features are planned for future development:

- [ ] Separate attendant/guard login with limited check-in permissions.
- [ ] Early checkout to release unused parking time.
- [ ] Payment integration through JazzCash, Easypaisa, or other Pakistani payment gateways.
- [ ] Email and SMS booking confirmations and reminders.
- [ ] HttpOnly cookie-based authentication for improved security.
- [ ] Road-based distance and estimated travel time.
- [ ] Improved booking and availability management.
- [ ] Better owner and driver dashboards.

---

🌍 Vision

ParkSlot aims to make urban parking smarter by connecting unused parking resources with people who need them.

By encouraging shared parking, the platform can help reduce unnecessary parking searches, improve the utilization of existing spaces, and contribute to a more efficient urban environment.

Park smarter. Share better. ParkSlot. 🚗

---

🏆 Hackathon

Developed for the Problem to Product Hackathon by GDG on Campus COMSATS Lahore.

Theme: Smart Society & Civic Innovation

---

<p align="center">
  Made with ❤️ to make urban parking smarter.
</p>