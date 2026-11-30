// Leaflet Map & Marker
let map = null;
let marker = null;

function setLocation(lat, lng) {
    document.getElementById("spotLat").value = Number(lat).toFixed(6);
    document.getElementById("spotLng").value = Number(lng).toFixed(6);

    if (marker) {
        marker.setLatLng([lat, lng]);
    } else if (map) {
        marker = L.marker([lat, lng]).addTo(map);
    }
}

function initMap() {
    map = L.map("map").setView(
        [PARKSLOT_CONFIG.map.lat, PARKSLOT_CONFIG.map.lng],
        PARKSLOT_CONFIG.map.zoom
    );

    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
    }).addTo(map);

    map.on("click", (e) => {
        setLocation(e.latlng.lat, e.latlng.lng);
    });
}

// Convert input value 'YYYY-MM-DDTHH:mm' to ISO string with '+05:00' offset
function formatToOffset5(datetimeLocalVal) {
    if (!datetimeLocalVal) return null;
    // ensure seconds included: YYYY-MM-DDTHH:mm:00+05:00
    const parts = datetimeLocalVal.split(":");
    let full = datetimeLocalVal;
    if (parts.length === 2) {
        full = datetimeLocalVal + ":00";
    }
    return `${full}+05:00`;
}

function addWindowRow() {
    const container = document.getElementById("windowsContainer");
    const row = document.createElement("div");
    row.className = "window-row";
    row.style.cssText = "display: flex; gap: 0.5rem; align-items: flex-end; margin-top: 8px;";

    row.innerHTML = `
        <div style="flex: 1;">
            <label style="font-size: 0.85rem;">Starts At</label>
            <input type="datetime-local" class="window-start" required style="width: 100%; padding: 6px; border-radius: 4px; border: 1px solid #ccc;">
        </div>
        <div style="flex: 1;">
            <label style="font-size: 0.85rem;">Ends At</label>
            <input type="datetime-local" class="window-end" required style="width: 100%; padding: 6px; border-radius: 4px; border: 1px solid #ccc;">
        </div>
        <button type="button" class="btn btn-remove" style="padding: 6px 10px; background: #ef4444; color: white; border: none; border-radius: 4px; cursor: pointer;">✕</button>
    `;

    row.querySelector(".btn-remove").addEventListener("click", () => {
        row.remove();
    });

    container.appendChild(row);
}

document.addEventListener("DOMContentLoaded", () => {
    initMap();

    // Add initial window row
    addWindowRow();

    document.getElementById("addWindowBtn").addEventListener("click", () => {
        addWindowRow();
    });

    // "Use my location" button
    document.getElementById("useLocationBtn").addEventListener("click", () => {
        if (!navigator.geolocation) {
            alert("Geolocation is not supported by your browser.");
            return;
        }

        const btn = document.getElementById("useLocationBtn");
        btn.textContent = "📍 Locating...";
        btn.disabled = true;

        navigator.geolocation.getCurrentPosition(
            (pos) => {
                const lat = pos.coords.latitude;
                const lng = pos.coords.longitude;
                setLocation(lat, lng);
                if (map) {
                    map.setView([lat, lng], 15);
                }
                btn.textContent = "📍 Use my location";
                btn.disabled = false;
            },
            (err) => {
                alert("Failed to get location: " + err.message);
                btn.textContent = "📍 Use my location";
                btn.disabled = false;
            },
            { enableHighAccuracy: true, timeout: 10000 }
        );
    });

    // Handle Owner Login
    const loginForm = document.getElementById("loginForm");
    const loginStatus = document.getElementById("loginStatus");

    loginForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        loginStatus.textContent = "Logging in...";
        loginStatus.className = "status-msg info";

        const email = document.getElementById("loginEmail").value.trim();
        const password = document.getElementById("loginPassword").value;

        try {
            const res = await fetch("/auth/login", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ email, password })
            });

            const data = await res.json();
            if (!res.ok) {
                throw new Error(data.detail || data.message || "Login failed");
            }

            if (data.user && data.user.role !== "owner") {
                throw new Error("Account role is not 'owner'. Spot listing requires an owner account.");
            }

            // Save token in localStorage and hide login form
            saveToken(data.access_token);
            syncAuthUI();
            loginStatus.textContent = `Logged in as ${data.user.name || data.user.email} (Owner)`;
            loginStatus.className = "status-msg success";
        } catch (err) {
            clearToken();
            syncAuthUI();
            loginStatus.textContent = "Login Error: " + err.message;
            loginStatus.className = "status-msg error";
        }
    });

    // Handle Spot Creation & Availability Submission
    const spotForm = document.getElementById("spotForm");
    const spotStatus = document.getElementById("spotStatus");

    spotForm.addEventListener("submit", async (e) => {
        e.preventDefault();

        if (!getToken()) {
            syncAuthUI();
            spotStatus.textContent = "Error: Please log in with your owner account above first.";
            spotStatus.className = "status-msg error";
            return;
        }

        const title = document.getElementById("spotTitle").value.trim();
        const address = document.getElementById("spotAddress").value.trim();
        const price_per_hour = parseFloat(document.getElementById("spotPrice").value);
        const lat = parseFloat(document.getElementById("spotLat").value);
        const lng = parseFloat(document.getElementById("spotLng").value);

        if (isNaN(lat) || isNaN(lng)) {
            spotStatus.textContent = "Error: Please tap on the map or use your location to select coordinates.";
            spotStatus.className = "status-msg error";
            return;
        }

        // Collect availability windows
        const startInputs = document.querySelectorAll(".window-start");
        const endInputs = document.querySelectorAll(".window-end");
        const windows = [];

        for (let i = 0; i < startInputs.length; i++) {
            const sVal = startInputs[i].value;
            const eVal = endInputs[i].value;
            if (!sVal || !eVal) {
                spotStatus.textContent = `Error: Please complete both start and end times for window #${i + 1}`;
                spotStatus.className = "status-msg error";
                return;
            }
            if (new Date(sVal) >= new Date(eVal)) {
                spotStatus.textContent = `Error: In window #${i + 1}, end time must be after start time.`;
                spotStatus.className = "status-msg error";
                return;
            }
            windows.push({
                starts_at: formatToOffset5(sVal),
                ends_at: formatToOffset5(eVal)
            });
        }

        spotStatus.textContent = "Creating spot...";
        spotStatus.className = "status-msg info";

        try {
            // Step 1: POST /spots
            const spotRes = await fetch("/spots", {
                method: "POST",
                headers: authHeaders({ "Content-Type": "application/json" }),
                body: JSON.stringify({
                    title,
                    address,
                    price_per_hour,
                    lat,
                    lng
                })
            });

            if (spotRes.status === 401) {
                clearToken();
                syncAuthUI();
                throw new Error("Session expired. Please log in again.");
            }

            const createdSpot = await spotRes.json();
            if (!spotRes.ok) {
                throw new Error(createdSpot.detail || "Failed to create parking spot.");
            }

            const spotId = createdSpot.id;

            // Step 2: POST /spots/{spot_id}/availability for each window
            if (windows.length > 0) {
                spotStatus.textContent = "Adding availability windows...";
                for (let i = 0; i < windows.length; i++) {
                    const availRes = await fetch(`/spots/${spotId}/availability`, {
                        method: "POST",
                        headers: authHeaders({ "Content-Type": "application/json" }),
                        body: JSON.stringify(windows[i])
                    });
                    if (availRes.status === 401) {
                        clearToken();
                        syncAuthUI();
                        throw new Error("Session expired. Please log in again.");
                    }
                    const availData = await availRes.json();
                    if (!availRes.ok) {
                        throw new Error(`Failed to add window #${i + 1}: ${availData.detail || "Unknown error"}`);
                    }
                }
            }

            spotStatus.textContent = `Success! Spot "${title}" created with ID: ${spotId} and ${windows.length} availability window(s).`;
            spotStatus.className = "status-msg success";
            spotForm.reset();
            if (marker && map) {
                map.removeLayer(marker);
                marker = null;
            }
        } catch (err) {
            spotStatus.textContent = "Submission Error: " + err.message;
            spotStatus.className = "status-msg error";
        }
    });
});
