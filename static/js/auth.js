// Shared JWT token helpers backed by localStorage
const PARKSLOT_TOKEN_KEY = "parkslot_token";

function getToken() {
    return localStorage.getItem(PARKSLOT_TOKEN_KEY);
}

function saveToken(token) {
    if (token) {
        localStorage.setItem(PARKSLOT_TOKEN_KEY, token);
    }
}

function clearToken() {
    localStorage.removeItem(PARKSLOT_TOKEN_KEY);
}

function authHeaders(extra = {}) {
    const token = getToken();
    if (!token) {
        return { ...extra };
    }
    return {
        ...extra,
        Authorization: `Bearer ${token}`
    };
}

// Sync login section and logout button visibility across pages
function syncAuthUI(authSectionId = "authSection") {
    const hasToken = Boolean(getToken());
    const authSection = document.getElementById(authSectionId);
    const logoutBtn = document.getElementById("logoutBtn");
    const navAuthLink = document.getElementById("navAuthLink");
    const navSignUpBtn = document.getElementById("navSignUpBtn");

    if (authSection) {
        authSection.style.display = hasToken ? "none" : "block";
    }
    if (logoutBtn) {
        logoutBtn.style.display = hasToken ? "inline-flex" : "none";
    }
    if (navAuthLink) {
        navAuthLink.style.display = hasToken ? "none" : "";
    }
    if (navSignUpBtn) {
        navSignUpBtn.style.display = hasToken ? "none" : "";
    }
}

document.addEventListener("DOMContentLoaded", () => {
    const logoutBtn = document.getElementById("logoutBtn");
    if (logoutBtn) {
        logoutBtn.addEventListener("click", () => {
            clearToken();
            window.location.href = "/";
        });
    }

    // Mobile hamburger navigation toggle
    const navToggle = document.getElementById("navToggle");
    const siteNav = document.getElementById("siteNav");
    if (navToggle && siteNav) {
        const closeMenu = () => {
            siteNav.classList.remove("is-open");
            navToggle.setAttribute("aria-expanded", "false");
        };

        navToggle.addEventListener("click", () => {
            const isOpen = siteNav.classList.toggle("is-open");
            navToggle.setAttribute("aria-expanded", String(isOpen));
        });

        siteNav.querySelectorAll("a").forEach((link) => {
            link.addEventListener("click", closeMenu);
        });

        // Highlight active page link in navbar
        const path = window.location.pathname;
        siteNav.querySelectorAll("a:not(.btn)").forEach((link) => {
            if (link.getAttribute("href") === path) {
                link.classList.add("is-active");
            }
        });
    }

    syncAuthUI();
});
