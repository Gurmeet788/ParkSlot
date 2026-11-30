// Map state
let map = null;
let driverMarker = null;
let driverLat = null;
let driverLng = null;
let spotMarkers = [];   // { marker, spotId }

// Currently selected spot for booking
let selectedSpot = null;
let bookingStart = null;
let bookingEnd = null;

// ── Utilities ────────────────────────────────────────────────────────────────

function setStatus(id, text, type) {
    const el = document.getElementById(id);
    el.textContent = text;
    el.className = "status-msg " + type;
}

function clearStatus(id) {
    const el = document.getElementById(id);
    el.textContent = "";
    el.className = "status-msg";
}

function formatToOffset5(localVal) {
    if (!localVal) return null;
    const withSeconds = localVal.length === 16 ? localVal + ":00" : localVal;
    return withSeconds + "+05:00";
}

function escapeHtml(str) {
    return String(str)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
}

// ── Map ───────────────────────────────────────────────────────────────────────

function initMap() {
    map = L.map("map").setView(
        [PARKSLOT_CONFIG.map.lat, PARKSLOT_CONFIG.map.lng],
        PARKSLOT_CONFIG.map.zoom
    );
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
    }).addTo(map);

    map.on("click", (e) => {
        setDriverPosition(e.latlng.lat, e.latlng.lng);
        document.getElementById("locationHint").textContent =
            `Position set to ${e.latlng.lat.toFixed(4)}, ${e.latlng.lng.toFixed(4)}`;
    });
}

function setDriverPosition(lat, lng) {
    driverLat = lat;
    driverLng = lng;
    if (driverMarker) {
        driverMarker.setLatLng([lat, lng]);
    } else {
        driverMarker = L.marker([lat, lng], {
            icon: L.divIcon({ className: "", html: "📍", iconSize: [28, 28], iconAnchor: [14, 28] })
        }).addTo(map).bindPopup("Your location");
    }
    map.setView([lat, lng], 14);
}

function clearSpotMarkers() {
    spotMarkers.forEach(({ marker }) => map.removeLayer(marker));
    spotMarkers = [];
}

function addSpotMarker(spot, index) {
    const marker = L.marker([spot.lat, spot.lng])
        .addTo(map)
        .bindPopup(`<strong>${escapeHtml(spot.title)}</strong><br>${escapeHtml(spot.address || "")}`);
    marker.on("click", () => selectSpot(spot, index));
    spotMarkers.push({ marker, spotId: spot.id });
    return marker;
}

function highlightMarker(index) {
    spotMarkers.forEach(({ marker }, i) => {
        const el = marker.getElement();
        if (el) {
            el.style.filter = i === index ? "hue-rotate(120deg) brightness(1.4)" : "";
        }
    });
    if (spotMarkers[index]) {
        spotMarkers[index].marker.openPopup();
    }
}

// ── Login ────────────────────────────────────────────────────────────────────

document.addEventListener("DOMContentLoaded", () => {
    initMap();

    document.getElementById("loginForm").addEventListener("submit", async (e) => {
        e.preventDefault();
        setStatus("loginStatus", "Logging in…", "info");

        const email = document.getElementById("loginEmail").value.trim();
        const password = document.getElementById("loginPassword").value;

        try {
            const res = await fetch("/auth/login", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ email, password })
            });
            const data = await res.json();
            if (!res.ok) throw new Error(data.detail || "Login failed");
            saveToken(data.access_token);
            syncAuthUI();
            setStatus("loginStatus", `Logged in as ${data.user.name || data.user.email}`, "success");
        } catch (err) {
            clearToken();
            syncAuthUI();
            setStatus("loginStatus", "Error: " + err.message, "error");
        }
    });

    // ── Geolocation ───────────────────────────────────────────────────────────

    document.getElementById("useLocationBtn").addEventListener("click", () => {
        if (!navigator.geolocation) {
            document.getElementById("locationHint").textContent =
                "Geolocation not supported — tap the map to set your location.";
            return;
        }
        const btn = document.getElementById("useLocationBtn");
        btn.textContent = "📍 Locating…";
        btn.disabled = true;

        navigator.geolocation.getCurrentPosition(
            (pos) => {
                setDriverPosition(pos.coords.latitude, pos.coords.longitude);
                document.getElementById("locationHint").textContent =
                    `Location set (${pos.coords.latitude.toFixed(4)}, ${pos.coords.longitude.toFixed(4)})`;
                btn.textContent = "📍 Use my location";
                btn.disabled = false;
            },
            (err) => {
                document.getElementById("locationHint").textContent =
                    "Location denied — tap the map to set your position.";
                btn.textContent = "📍 Use my location";
                btn.disabled = false;
            },
            { enableHighAccuracy: true, timeout: 10000 }
        );
    });

    // ── Search ────────────────────────────────────────────────────────────────

    document.getElementById("searchBtn").addEventListener("click", async () => {
        clearStatus("searchStatus");
        const startVal = document.getElementById("searchStart").value;
        const endVal   = document.getElementById("searchEnd").value;

        if (!startVal || !endVal) {
            setStatus("searchStatus", "Please enter start and end times.", "error");
            return;
        }
        if (!driverLat || !driverLng) {
            setStatus("searchStatus", "Please set your location first (button or tap map).", "error");
            return;
        }

        const start = formatToOffset5(startVal);
        const end   = formatToOffset5(endVal);
        bookingStart = start;
        bookingEnd   = end;

        const params = new URLSearchParams({ lat: driverLat, lng: driverLng, radius_km: 5, start, end });
        setStatus("searchStatus", "Searching…", "info");

        try {
            const res = await fetch("/spots/search?" + params);
            const data = await res.json();
            if (!res.ok) throw new Error(data.detail || "Search failed");

            clearSpotMarkers();
            const list = document.getElementById("resultsList");
            list.innerHTML = "";

            if (!data.spots || data.spots.length === 0) {
                setStatus("searchStatus", "No spots found in this area and time range.", "info");
                document.getElementById("resultsSection").style.display = "none";
                return;
            }

            clearStatus("searchStatus");
            document.getElementById("resultsSection").style.display = "block";
            document.getElementById("bookingSection").style.display = "none";
            document.getElementById("confirmSection").style.display = "none";

            data.spots.forEach((spot, i) => {
                addSpotMarker(spot, i);
                const li = document.createElement("li");
                li.dataset.index = i;
                li.style.cssText = "padding: 0.85rem; border: 1px solid var(--border); border-radius: 8px; margin-bottom: 0.6rem; cursor: pointer; transition: background 0.15s;";
                li.innerHTML = `
                    <div style="font-weight: 600;">${escapeHtml(spot.title)}</div>
                    <div style="color: var(--muted); font-size: 0.9rem;">${escapeHtml(spot.address || "")}</div>
                    <div style="margin-top: 0.3rem; font-size: 0.9rem;">
                        📏 ${spot.distance_km} km away &nbsp;·&nbsp; 💰 ${escapeHtml(formatPricePerHour(spot.price_per_hour))}
                    </div>`;
                li.addEventListener("mouseenter", () => li.style.background = "var(--bg)");
                li.addEventListener("mouseleave", () => li.style.background = "");
                li.addEventListener("click", () => selectSpot(spot, i));
                list.appendChild(li);
            });
        } catch (err) {
            setStatus("searchStatus", "Error: " + err.message, "error");
        }
    });

    // ── Booking ───────────────────────────────────────────────────────────────

    document.getElementById("bookingForm").addEventListener("submit", async (e) => {
        e.preventDefault();
        clearStatus("bookingStatus");

        if (!getToken()) {
            syncAuthUI();
            setStatus("bookingStatus", "Please log in first.", "error");
            return;
        }
        if (!selectedSpot) {
            setStatus("bookingStatus", "No spot selected.", "error");
            return;
        }

        const plate = document.getElementById("plateNumber").value.trim();
        setStatus("bookingStatus", "Booking…", "info");

        try {
            const res = await fetch("/bookings", {
                method: "POST",
                headers: authHeaders({ "Content-Type": "application/json" }),
                body: JSON.stringify({
                    spot_id: selectedSpot.id,
                    start: bookingStart,
                    end: bookingEnd,
                    plate_number: plate
                })
            });
            if (res.status === 401) {
                clearToken();
                syncAuthUI();
                setStatus("bookingStatus", "Session expired. Please log in again.", "error");
                return;
            }
            const data = await res.json();

            if (res.status === 409) {
                setStatus("bookingStatus", "Slot already taken. Try a different time.", "error");
                return;
            }
            if (res.status === 422) {
                const detail = Array.isArray(data.detail) ? data.detail.map(d => d.msg).join("; ") : (data.detail || "Outside available hours");
                setStatus("bookingStatus", detail, "error");
                return;
            }
            if (!res.ok) throw new Error(data.detail || "Booking failed");

            // Success
            const bookingId = data.id;
            document.getElementById("bookingSection").style.display = "none";
            document.getElementById("confirmSection").style.display = "block";
            document.getElementById("confirmDetails").innerHTML = `
                <p><strong>Spot:</strong> ${escapeHtml(selectedSpot.title)}</p>
                <p><strong>Address:</strong> ${escapeHtml(selectedSpot.address || "")}</p>
                <p><strong>From:</strong> ${escapeHtml(formatPakistanTime(bookingStart))}</p>
                <p><strong>To:</strong> ${escapeHtml(formatPakistanTime(bookingEnd))}</p>
                <p><strong>Plate:</strong> ${escapeHtml(plate)}</p>
                <p><strong>Status:</strong> confirmed</p>`;

            // Load QR image
            fetchQr(bookingId);
        } catch (err) {
            setStatus("bookingStatus", "Error: " + err.message, "error");
        }
    });
});

// ── Select Spot ───────────────────────────────────────────────────────────────

function selectSpot(spot, index) {
    selectedSpot = spot;
    highlightMarker(index);

    document.getElementById("bookingSection").style.display = "block";
    document.getElementById("confirmSection").style.display = "none";
    clearStatus("bookingStatus");

    document.getElementById("selectedSpotInfo").innerHTML = `
        <strong>${escapeHtml(spot.title)}</strong>
        <div style="color: var(--muted); font-size: 0.9rem;">${escapeHtml(spot.address || "")}</div>
        <div style="margin-top: 0.3rem; font-size: 0.9rem;">
            📏 ${spot.distance_km} km &nbsp;·&nbsp; 💰 ${escapeHtml(formatPricePerHour(spot.price_per_hour))}
        </div>`;

    document.getElementById("bookingSection").scrollIntoView({ behavior: "smooth", block: "start" });
}

// ── QR image (fetched with Authorization header, displayed as blob URL) ───────

async function fetchQr(bookingId) {
    if (!getToken()) return;
    try {
        const res = await fetch(`/bookings/${bookingId}/qr`, {
            headers: authHeaders()
        });
        if (res.status === 401) {
            clearToken();
            syncAuthUI();
            throw new Error("Unauthorized");
        }
        if (!res.ok) throw new Error("QR fetch failed");
        const blob = await res.blob();
        const url = URL.createObjectURL(blob);
        document.getElementById("qrImage").src = url;
    } catch (err) {
        document.getElementById("qrImage").alt = "QR code unavailable";
    }
}
