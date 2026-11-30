// Keep auth token strictly in memory (never localStorage)
let authToken = null;
let mode = "signup"; // "signup" | "login"
let selectedRole = null; // "owner" | "driver" | null

function showError(msg) {
    const box = document.getElementById("errorBox");
    box.textContent = msg;
    box.style.display = "block";
}

function clearError() {
    const box = document.getElementById("errorBox");
    box.textContent = "";
    box.style.display = "none";
}

function selectRole(role) {
    selectedRole = role === "owner" || role === "driver" ? role : null;
    document.querySelectorAll(".role-card").forEach((card) => {
        const active = card.dataset.role === selectedRole;
        card.classList.toggle("is-selected", active);
        card.setAttribute("aria-pressed", active ? "true" : "false");
    });
}

function setMode(nextMode) {
    mode = nextMode;
    clearError();

    const isSignup = mode === "signup";
    document.getElementById("authHeading").textContent = isSignup
        ? "Create your account"
        : "Welcome back";
    document.getElementById("nameGroup").style.display = isSignup ? "block" : "none";
    document.getElementById("roleGroup").style.display = isSignup ? "block" : "none";
    document.getElementById("submitBtn").textContent = isSignup ? "Create account" : "Log in";
    document.getElementById("authPassword").setAttribute(
        "autocomplete",
        isSignup ? "new-password" : "current-password"
    );
    document.getElementById("toggleModeLink").textContent = isSignup
        ? "Already have an account? Log in"
        : "New here? Sign up";
}

function redirectByRole(role) {
    if (role === "owner") {
        window.location.href = "/list-spot";
    } else {
        window.location.href = "/search";
    }
}

document.addEventListener("DOMContentLoaded", () => {
    // Pre-select role from ?role=owner or ?role=driver if valid
    const params = new URLSearchParams(window.location.search);
    const initialRole = params.get("role");
    if (initialRole === "owner" || initialRole === "driver") {
        selectRole(initialRole);
    }

    document.querySelectorAll(".role-card").forEach((card) => {
        card.addEventListener("click", () => {
            selectRole(card.dataset.role);
            clearError();
        });
    });

    document.getElementById("toggleModeLink").addEventListener("click", (e) => {
        e.preventDefault();
        setMode(mode === "signup" ? "login" : "signup");
    });

    const form = document.getElementById("authForm");
    const submitBtn = document.getElementById("submitBtn");

    form.addEventListener("submit", async (e) => {
        e.preventDefault();
        clearError();

        const name = document.getElementById("authName").value.trim();
        const email = document.getElementById("authEmail").value.trim();
        const password = document.getElementById("authPassword").value;

        // Client-side validation before sending
        if (mode === "signup" && !name) {
            showError("Please enter your name.");
            return;
        }
        if (!email.includes("@")) {
            showError("Please enter a valid email address.");
            return;
        }
        if (password.length < 8) {
            showError("Password must be at least 8 characters.");
            return;
        }
        if (mode === "signup" && !selectedRole) {
            showError("Please choose whether you have a spot or need parking.");
            return;
        }

        submitBtn.disabled = true;

        try {
            if (mode === "signup") {
                const regRes = await fetch("/auth/register", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ name, email, password, role: selectedRole })
                });

                if (regRes.status === 409) {
                    showError("This email is already registered. Try logging in.");
                    return;
                }
                if (!regRes.ok) {
                    showError("Something went wrong. Please try again.");
                    return;
                }
            }

            const loginRes = await fetch("/auth/login", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ email, password })
            });

            if (loginRes.status === 401) {
                showError("Wrong email or password.");
                return;
            }
            if (!loginRes.ok) {
                showError("Something went wrong. Please try again.");
                return;
            }

            const loginData = await loginRes.json();
            authToken = loginData.access_token || null;

            const resolvedRole = (loginData.user && loginData.user.role) || selectedRole;
            redirectByRole(resolvedRole);
        } catch (_) {
            showError("Something went wrong. Please try again.");
        } finally {
            submitBtn.disabled = false;
        }
    });
});
