(() => {
    const accessKey = "access_token";
    const refreshKey = "refresh_token";
    const currentUserKey = "current_user";
    const tokenStores = [window.localStorage, window.sessionStorage];
    const sidebar = document.getElementById("sidebar");
    const overlay = document.getElementById("overlay-bg");
    const menuButton = document.getElementById("menu-button");
    const closeButton = document.getElementById("sidebar-close");
    const logoutButton = document.getElementById("logout-button");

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

    const findStoredValue = (key) => {
        for (const store of tokenStores) {
            const value = store.getItem(key);
            if (value) return { store, value };
        }
        return null;
    };

    const clearAuth = () => {
        for (const store of tokenStores) {
            store.removeItem(accessKey);
            store.removeItem(refreshKey);
            store.removeItem(currentUserKey);
        }
    };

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

    const refreshAccessToken = async (store) => {
        const refresh = store.getItem(refreshKey);
        if (!refresh) return null;
        const response = await fetch("/api/v1/auth/token/refresh/", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ refresh }),
        });
        if (!response.ok) return null;
        const result = await response.json();
        if (result.access) {
            store.setItem(accessKey, result.access);
            return result.access;
        }
        return null;
    };

    const requestCurrentUser = async (stored) => {
        let access = stored.value;
        let response = await fetch("/api/v1/auth/me/", {
            headers: { Authorization: `Bearer ${access}` },
        });
        if (response.status === 401) {
            access = await refreshAccessToken(stored.store);
            if (access) {
                response = await fetch("/api/v1/auth/me/", {
                    headers: { Authorization: `Bearer ${access}` },
                });
            }
        }
        if (!response.ok) return null;
        return response.json();
    };

    const setUserIdentity = (user) => {
        const fullName = [user.first_name, user.last_name].filter(Boolean).join(" ");
        const displayName = fullName || user.email?.split("@")[0] || "Admin";
        const initials = displayName.trim().charAt(0).toUpperCase() || "A";
        const sidebarName = document.getElementById("sidebar-name");
        if (sidebarName) sidebarName.textContent = displayName;
        for (const avatar of [
            document.getElementById("sidebar-avatar"),
            document.getElementById("topbar-avatar"),
        ]) {
            if (avatar) {
                avatar.textContent = initials;
                avatar.setAttribute("aria-label", displayName);
            }
        }
    };

    menuButton?.addEventListener("click", openSidebar);
    closeButton?.addEventListener("click", closeSidebar);
    overlay?.addEventListener("click", closeSidebar);
    document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeSidebar(); });

    logoutButton?.addEventListener("click", async () => {
        const storedRefresh = findStoredValue(refreshKey);
        if (storedRefresh) {
            try {
                await fetch("/api/v1/auth/logout/", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ refresh: storedRefresh.value }),
                });
            } catch (_) {}
        }
        clearAuth();
        window.location.assign("/admin-portal/login/");
    });

    const storedAccess = findStoredValue(accessKey);
    if (!storedAccess) {
        window.location.replace("/admin-portal/login/");
        return;
    }

    requestCurrentUser(storedAccess)
        .then((user) => {
            if (!user) { clearAuth(); window.location.replace("/admin-portal/login/"); return; }
            const isAdmin = user.role === "ADMIN" || user.is_staff || user.is_superuser;
            if (!isAdmin) { clearAuth(); window.location.replace("/admin-portal/login/"); return; }
            setUserIdentity(user);
            storedAccess.store.setItem(currentUserKey, JSON.stringify(user));
        })
        .catch(() => { clearAuth(); window.location.replace("/admin-portal/login/"); });
})();
