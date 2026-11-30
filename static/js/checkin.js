let currentToken = null;
let html5QrCode = null;
let isScannerRunning = false;
let lastScannedToken = null;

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

// Stop the camera cleanly if it is active
async function stopScanner() {
    if (html5QrCode && isScannerRunning) {
        isScannerRunning = false;
        try {
            await html5QrCode.stop();
        } catch (_) {
            // Ignore stop errors during page unload
        }
    }
}

// Start back-camera QR scanning
async function startScanner() {
    if (typeof Html5Qrcode === "undefined") {
        setStatus("cameraStatus", "QR scanner library failed to load. Use the manual token box below.", "error");
        return;
    }

    html5QrCode = new Html5Qrcode("qrReader");
    try {
        await html5QrCode.start(
            { facingMode: "environment" },
            { fps: 10, qrbox: { width: 250, height: 250 } },
            (decodedText) => {
                const token = decodedText.trim();
                if (!token || token === lastScannedToken) return;
                lastScannedToken = token;
                document.getElementById("tokenInput").value = token;
                lookupToken(token);
            },
            () => {
                // Ignore per-frame decode misses
            }
        );
        isScannerRunning = true;
        clearStatus("cameraStatus");
    } catch (err) {
        const msg = String(err || "").toLowerCase();
        if (msg.includes("permission") || msg.includes("notallowed") || msg.includes("denied")) {
            setStatus(
                "cameraStatus",
                "Camera permission was denied. Please allow camera access or enter the token manually below.",
                "error"
            );
        } else {
            setStatus(
                "cameraStatus",
                "Could not start camera (" + (err.message || err) + "). Please use the manual token box below.",
                "error"
            );
        }
    }
}

// Look up booking details via GET /verify/{token} (no login required)
async function lookupToken(token) {
    clearStatus("lookupStatus");
    clearStatus("checkinStatus");
    currentToken = token;

    const verifySection = document.getElementById("verifySection");
    const checkinBtn = document.getElementById("checkinBtn");
    checkinBtn.style.display = "none";

    setStatus("lookupStatus", "Looking up booking...", "info");

    try {
        const res = await fetch(`/verify/${encodeURIComponent(token)}`);
        const data = await res.json();

        if (!res.ok) {
            verifySection.style.display = "none";
            setStatus("lookupStatus", data.detail || "Booking not found.", "error");
            return;
        }

        clearStatus("lookupStatus");
        document.getElementById("detailTitle").textContent = data.spot_title || "";
        document.getElementById("detailAddress").textContent = data.address || "";
        document.getElementById("detailStart").textContent = formatPakistanTime(data.starts_at);
        document.getElementById("detailEnd").textContent = formatPakistanTime(data.ends_at);
        document.getElementById("detailPlate").textContent = data.plate_number || "";
        const msg = (data.message || "").startsWith("Check-in opens at ")
            ? `Check-in opens at ${formatPakistanTime(data.starts_at)}`
            : (data.message || "");
        document.getElementById("detailMessage").textContent = msg;

        verifySection.style.display = "block";
        if (data.can_check_in) {
            checkinBtn.style.display = "inline-flex";
        }
    } catch (err) {
        verifySection.style.display = "none";
        setStatus("lookupStatus", "Lookup error: " + err.message, "error");
    }
}

document.addEventListener("DOMContentLoaded", () => {
    startScanner();

    // Stop camera when leaving or closing the page
    window.addEventListener("pagehide", stopScanner);
    window.addEventListener("beforeunload", stopScanner);

    // Owner login
    document.getElementById("loginForm").addEventListener("submit", async (e) => {
        e.preventDefault();
        setStatus("loginStatus", "Logging in...", "info");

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
                throw new Error(data.detail || "Login failed");
            }
            if (data.user && data.user.role !== "owner") {
                throw new Error("Account is not an owner account.");
            }
            saveToken(data.access_token);
            syncAuthUI();
            setStatus("loginStatus", `Logged in as ${data.user.name || data.user.email}`, "success");
        } catch (err) {
            clearToken();
            syncAuthUI();
            setStatus("loginStatus", "Login error: " + err.message, "error");
        }
    });

    // Manual token lookup
    document.getElementById("lookupForm").addEventListener("submit", (e) => {
        e.preventDefault();
        const token = document.getElementById("tokenInput").value.trim();
        if (!token) return;
        lastScannedToken = token;
        lookupToken(token);
    });

    // Check-in button
    document.getElementById("checkinBtn").addEventListener("click", async () => {
        clearStatus("checkinStatus");

        if (!getToken()) {
            syncAuthUI();
            setStatus("checkinStatus", "Please log in as the spot owner above first.", "error");
            return;
        }
        if (!currentToken) {
            setStatus("checkinStatus", "No booking token selected.", "error");
            return;
        }

        const btn = document.getElementById("checkinBtn");
        btn.disabled = true;
        setStatus("checkinStatus", "Checking in...", "info");

        try {
            const res = await fetch(`/verify/${encodeURIComponent(currentToken)}/checkin`, {
                method: "POST",
                headers: authHeaders()
            });
            if (res.status === 401) {
                clearToken();
                syncAuthUI();
                setStatus("checkinStatus", "Session expired. Please log in again.", "error");
                btn.disabled = false;
                return;
            }
            const data = await res.json();

            if (!res.ok) {
                setStatus("checkinStatus", data.detail || "Check-in failed.", "error");
                btn.disabled = false;
                return;
            }

            setStatus("checkinStatus", data.message || "Checked in", "success");
            document.getElementById("detailMessage").textContent = "Checked in";
            btn.style.display = "none";
            await stopScanner();
        } catch (err) {
            setStatus("checkinStatus", "Check-in error: " + err.message, "error");
            btn.disabled = false;
        }
    });
});
