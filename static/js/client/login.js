(() => {
    const form = document.getElementById("client-login-form");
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

    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        errorMessage.hidden = true;

        if (!form.reportValidity()) {
            return;
        }

        const originalLabel = submitButton.textContent;
        submitButton.disabled = true;
        submitButton.textContent = "Signing in...";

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
                throw new Error(detail || "Unable to sign in. Check your details and try again.");
            }

            const storage = document.getElementById("remember-me").checked
                ? window.localStorage
                : window.sessionStorage;
            const otherStorage = storage === window.localStorage
                ? window.sessionStorage
                : window.localStorage;

            otherStorage.removeItem("access_token");
            otherStorage.removeItem("refresh_token");
            storage.setItem("access_token", result.access);
            storage.setItem("refresh_token", result.refresh);
            storage.setItem("current_user", JSON.stringify(result.user));

            const profileResponse = await fetch("/api/v1/clients/profile/", {
                headers: { Authorization: `Bearer ${result.access}` },
            });
            const profile = profileResponse.ok ? await profileResponse.json() : null;
            const isIncomplete = profile && (!profile.location?.trim() || !profile.fitness_goal?.trim());
            window.location.assign(isIncomplete
                ? "/clients/profile/#complete-profile"
                : "/client/dashboard/");
        } catch (error) {
            errorMessage.textContent = error instanceof Error
                ? error.message
                : "Unable to sign in. Please try again.";
            errorMessage.hidden = false;
        } finally {
            submitButton.disabled = false;
            submitButton.textContent = originalLabel;
        }
    });
})();