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

    const findStoredValue = (key) => {
        for (const store of tokenStores) {
            const value = store.getItem(key);
            if (value) {
                return { store, value };
            }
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
        if (!refresh) {
            return null;
        }

        const response = await fetch("/api/v1/auth/token/refresh/", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ refresh }),
        });
        if (!response.ok) {
            return null;
        }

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

        if (!response.ok) {
            return null;
        }
        return response.json();
    };

    const setUserIdentity = (user) => {
        const fullName = [user.first_name, user.last_name].filter(Boolean).join(" ");
        const displayName = fullName || user.username || user.email?.split("@")[0] || "there";
        const firstName = displayName.split(/\s+/)[0];
        const sidebarName = document.getElementById("sidebar-name");
        const greetingName = document.getElementById("greeting-name");
        const initials = displayName.trim().charAt(0).toUpperCase() || "F";

        if (sidebarName) {
            sidebarName.textContent = displayName;
        }
        if (greetingName) {
            greetingName.textContent = `, ${firstName}`;
        }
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

    const wireLocalActions = () => {
        document.querySelectorAll("[data-toggle-like]").forEach((button) => {
            button.addEventListener("click", () => {
                const liked = button.getAttribute("aria-pressed") === "true";
                const count = button.querySelector("span");
                const currentCount = Number.parseInt(count?.textContent || "0", 10);
                button.setAttribute("aria-pressed", String(!liked));
                if (count) {
                    count.textContent = String(currentCount + (liked ? -1 : 1));
                }
            });
        });

        document.querySelectorAll(".follow-button").forEach((button) => {
            button.addEventListener("click", () => {
                const following = button.getAttribute("aria-pressed") === "true";
                button.setAttribute("aria-pressed", String(!following));
                button.textContent = following ? "Follow" : "Following";
            });
        });

        document.querySelectorAll("[data-share]").forEach((button) => {
            button.addEventListener("click", async () => {
                const shareData = { title: "Fittner fitness update", url: window.location.href };
                try {
                    if (navigator.share) {
                        await navigator.share(shareData);
                    } else if (navigator.clipboard) {
                        await navigator.clipboard.writeText(shareData.url);
                        button.querySelector("span").textContent = "Copied";
                    }
                } catch (error) {
                    if (error instanceof Error && error.name !== "AbortError") {
                        console.error("Unable to share this update:", error);
                    }
                }
            });
        });
    };

    menuButton?.addEventListener("click", openSidebar);
    closeButton?.addEventListener("click", closeSidebar);
    overlay?.addEventListener("click", closeSidebar);
    document.addEventListener("keydown", (event) => {
        if (event.key === "Escape") {
            closeSidebar();
        }
    });

    logoutButton?.addEventListener("click", async () => {
        const storedRefresh = findStoredValue(refreshKey);
        if (storedRefresh) {
            try {
                await fetch("/api/v1/auth/logout/", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ refresh: storedRefresh.value }),
                });
            } catch (error) {
                console.error("Unable to revoke the session:", error);
            }
        }
        clearAuth();
        window.location.assign("/client/login/");
    });

    wireLocalActions();

    const storedAccess = findStoredValue(accessKey);
    if (!storedAccess) {
        window.location.replace("/client/login/");
        return;
    }

    requestCurrentUser(storedAccess)
        .then((user) => {
            if (!user) {
                clearAuth();
                window.location.replace("/client/login/");
                return;
            }
            if (user.role && user.role !== "CLIENT") {
                clearAuth();
                window.location.replace("/client/login/");
                return;
            }
            setUserIdentity(user);
            storedAccess.store.setItem(currentUserKey, JSON.stringify(user));
            fetch("/api/v1/clients/profile/", {
                headers: { Authorization: `Bearer ${storedAccess.store.getItem(accessKey)}` },
            })
                .then((response) => response.ok ? response.json() : null)
                .then((profile) => {
                    const completionLink = document.getElementById("complete-profile-link");
                    const isIncomplete = profile && (!profile.location?.trim() || !profile.fitness_goal?.trim());
                    if (completionLink && isIncomplete) {
                        completionLink.hidden = false;
                        completionLink.style.display = "inline-flex";
                    }
                })
                .catch((error) => console.error("Unable to check profile completion:", error));
        })
        .catch((error) => {
            console.error("Unable to verify the current session:", error);
            clearAuth();
            window.location.replace("/client/login/");
        });
})();
