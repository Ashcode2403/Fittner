import { clearAuth, getStorage, getToken, trainerApiFetch } from '/static/js/api.js';

(() => {
    const refreshKey = "refresh_token";
    const currentUserKey = "current_user";
    const sidebar = document.getElementById("sidebar");
    const overlay = document.getElementById("overlay-bg");
    const menuButton = document.getElementById("menu-button");
    const closeButton = document.getElementById("sidebar-close");
    const logoutButton = document.getElementById("logout-button");

    // Active nav highlight based on current URL
    const currentPath = window.location.pathname;
    document.querySelectorAll(".sidebar-nav .nav-item").forEach((link) => {
        link.classList.remove("active");
        link.removeAttribute("aria-current");
        const href = link.getAttribute("href");
        if (href && currentPath.startsWith(href) && href !== "/") {
            link.classList.add("active");
            link.setAttribute("aria-current", "page");
        }
    });

    const closeSidebar = () => {
        sidebar?.classList.remove("open");
        overlay?.classList.remove("open");
        menuButton?.setAttribute("aria-expanded", "false");
    };

    const openSidebar = () => {
        sidebar?.classList.add("open");
        overlay?.classList.add("open");
        menuButton?.setAttribute("aria-expanded", "true");
    };

    const setUserIdentity = (user) => {
        const fullName = [user.first_name, user.last_name].filter(Boolean).join(" ");
        const displayName = fullName || user.email?.split("@")[0] || "Trainer";
        const initials = displayName.trim().charAt(0).toUpperCase() || "T";
        const sidebarName = document.getElementById("sidebar-name");
        if (sidebarName) sidebarName.textContent = displayName;
        for (const avatar of [
            document.getElementById("sidebar-avatar"),
            document.getElementById("topbar-avatar"),
        ]) {
            if (avatar) {
                if (user.profile_photo) {
                    const img = document.createElement("img");
                    img.src = user.profile_photo;
                    img.alt = displayName;
                    img.style.cssText = "width: 100%; height: 100%; object-fit: cover; border-radius: inherit; display: block;";
                    img.onerror = () => {
                        avatar.textContent = initials;
                        avatar.style.background = "";
                    };
                    avatar.textContent = "";
                    avatar.style.background = "transparent";
                    avatar.appendChild(img);
                } else {
                    avatar.textContent = initials;
                    avatar.style.background = "";
                }
                avatar.setAttribute("aria-label", displayName);
            }
        }
    };

    // Load unread notification count
    const loadNotificationCount = async () => {
        try {
            const res = await trainerApiFetch("/api/v1/notifications/unread-count/");
            if (res.ok) {
                const data = await res.json();
                const dot = document.getElementById("notification-dot");
                if (dot) {
                    dot.style.display = data.unread_count > 0 ? "block" : "none";
                }
            }
        } catch (_) {}
    };

    menuButton?.addEventListener("click", openSidebar);
    closeButton?.addEventListener("click", closeSidebar);
    overlay?.addEventListener("click", closeSidebar);
    document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeSidebar(); });

    logoutButton?.addEventListener("click", async () => {
        const refresh = getToken(refreshKey);
        if (refresh) {
            try {
                await fetch("/api/v1/auth/logout/", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ refresh }),
                });
            } catch (_) {}
        }
        clearAuth();
        window.location.assign("/trainer/login/");
    });

    const storage = getStorage();
    if (!storage) {
        window.location.replace("/trainer/login/");
        return;
    }

    // Immediately restore cached identity to prevent avatar flicker
    const cachedUser = storage.getItem(currentUserKey);
    if (cachedUser) {
        try {
            setUserIdentity(JSON.parse(cachedUser));
        } catch (_) {}
    }

    trainerApiFetch("/api/v1/auth/me/")
        .then(async (response) => {
            if (!response?.ok) return null;
            return response.json();
        })
        .then(async (user) => {
            if (!user) { clearAuth(); window.location.replace("/trainer/login/"); return; }
            if (user.role && user.role !== "TRAINER") { clearAuth(); window.location.replace("/trainer/login/"); return; }

            // If profile_photo wasn't on user, also check trainer profile
            if (!user.profile_photo) {
                try {
                    const profRes = await trainerApiFetch("/api/v1/trainers/profile/");
                    if (profRes && profRes.ok) {
                        const prof = await profRes.json();
                        if (prof.profile_photo) {
                            user.profile_photo = prof.profile_photo;
                        }
                    }
                } catch (_) {}
            }

            setUserIdentity(user);
            storage.setItem(currentUserKey, JSON.stringify(user));
            loadNotificationCount();
        })
        .catch(() => { clearAuth(); window.location.replace("/trainer/login/"); });
})();
