(() => {
    const form = document.getElementById("admin-login-form");
    const password = document.getElementById("password");
    const togglePassword = document.getElementById("toggle-password");
    const errorMessage = document.getElementById("login-error");
    const submitButton = document.getElementById("login-submit");

    if (!form || !password || !togglePassword || !errorMessage || !submitButton) {
        return;
    }

    togglePassword.addEventListener("click", () => {
        const showing = password.type === "password";
        password.type = showing ? "text" : "password";
        togglePassword.setAttribute("aria-label", showing ? "Hide password" : "Show password");
        togglePassword.title = showing ? "Hide password" : "Show password";
    });

    const urlParams = new URLSearchParams(window.location.search);
    if (urlParams.get("error") === "forbidden") {
        errorMessage.textContent = "Access denied: Your account does not have platform administrator privileges.";
        errorMessage.hidden = false;
    }

    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        errorMessage.hidden = true;

        if (!form.reportValidity()) {
            return;
        }

        const originalLabel = submitButton.textContent;
        submitButton.disabled = true;
        submitButton.textContent = "Authenticating...";

        try {
            const response = await fetch("/api/v1/auth/login/", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    email: form.elements.email.value.trim(),
                    password: form.elements.password.value,
                }),
            });
            const result = await response.json();

            if (!response.ok) {
                const detail = result.detail || result.message || result.non_field_errors?.[0];
                throw new Error(detail || "Unable to sign in. Check your credentials and try again.");
            }

            const isAdmin = result.user && (result.user.role === "ADMIN" || result.user.is_staff || result.user.is_superuser);
            if (!isAdmin) {
                throw new Error("Access denied. This account does not possess administrative privileges.");
            }

            const remember = document.getElementById("remember-me")?.checked;
            const storage = remember ? window.localStorage : window.sessionStorage;
            const otherStorage = remember ? window.sessionStorage : window.localStorage;

            otherStorage.removeItem("access_token");
            otherStorage.removeItem("refresh_token");
            otherStorage.removeItem("fittner_access");
            otherStorage.removeItem("fittner_refresh");

            storage.setItem("access_token", result.access);
            storage.setItem("refresh_token", result.refresh);
            storage.setItem("fittner_access", result.access);
            storage.setItem("fittner_refresh", result.refresh);
            storage.setItem("current_user", JSON.stringify(result.user));

            const params = new URLSearchParams(window.location.search);
            const nextUrl = params.get("next");
            if (nextUrl && nextUrl.startsWith("/") && !nextUrl.startsWith("//")) {
                window.location.assign(nextUrl);
            } else {
                window.location.assign("/admin-portal/dashboard/");
            }
        } catch (error) {
            errorMessage.textContent = error instanceof Error
                ? error.message
                : "Authentication failed. Please try again.";
            errorMessage.hidden = false;
        } finally {
            submitButton.disabled = false;
            submitButton.textContent = originalLabel;
        }
    });
})();
