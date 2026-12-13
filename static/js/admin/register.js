document.addEventListener("DOMContentLoaded", () => {
    const registerForm = document.getElementById("registerForm");
    if (!registerForm) return;

    const emailInput = document.getElementById("email");
    const phoneInput = document.getElementById("phone");
    const passwordInput = document.getElementById("password");
    const passwordConfirmInput = document.getElementById("password_confirm");
    const termsInput = document.getElementById("terms");

    const registerButton = document.getElementById("registerButton");
    const registerButtonText = document.getElementById("registerButtonText");

    const registerError = document.getElementById("registerError");
    const registerSuccess = document.getElementById("registerSuccess");

    function showError(message) {
        registerSuccess.style.display = "none";
        registerSuccess.textContent = "";
        registerError.textContent = message;
        registerError.style.display = "block";
    }

    function showSuccess(message) {
        registerError.style.display = "none";
        registerError.textContent = "";
        registerSuccess.textContent = message;
        registerSuccess.style.display = "block";
    }

    function clearMessages() {
        registerError.style.display = "none";
        registerError.textContent = "";
        registerSuccess.style.display = "none";
        registerSuccess.textContent = "";
    }

    function getErrorMessage(data) {
        if (!data) return "Registration failed. Please try again.";
        if (typeof data.detail === "string") return data.detail;
        if (typeof data.error === "string") return data.error;
        if (Array.isArray(data.non_field_errors)) return data.non_field_errors.join(" ");

        const fields = ["email", "phone", "password", "password_confirm", "role"];
        for (const field of fields) {
            if (data[field]) {
                if (Array.isArray(data[field])) return data[field].join(" ");
                if (typeof data[field] === "string") return data[field];
            }
        }
        for (const key in data) {
            if (Array.isArray(data[key])) return data[key].join(" ");
            if (typeof data[key] === "string") return data[key];
        }
        return "Registration failed. Please check your details.";
    }

    document.querySelectorAll(".toggle-pw").forEach((button) => {
        button.addEventListener("click", () => {
            const targetId = button.dataset.target;
            const input = document.getElementById(targetId);
            if (!input) return;
            if (input.type === "password") {
                input.type = "text";
                button.setAttribute("aria-label", "Hide password");
            } else {
                input.type = "password";
                button.setAttribute("aria-label", "Show password");
            }
        });
    });

    registerForm.addEventListener("submit", async (event) => {
        event.preventDefault();
        clearMessages();

        const email = emailInput.value.trim();
        const phone = phoneInput.value.trim();
        const password = passwordInput.value;
        const passwordConfirm = passwordConfirmInput.value;

        if (!email) { showError("Please enter your admin email address."); emailInput.focus(); return; }
        if (!phone) { showError("Please enter your phone number."); phoneInput.focus(); return; }
        if (!password) { showError("Please create a password."); passwordInput.focus(); return; }
        if (!passwordConfirm) { showError("Please confirm your password."); passwordConfirmInput.focus(); return; }
        if (password !== passwordConfirm) { showError("Passwords do not match."); passwordConfirmInput.focus(); return; }
        if (!termsInput.checked) { showError("Please confirm your acknowledgement of administrative responsibilities."); termsInput.focus(); return; }

        registerButton.disabled = true;
        registerButtonText.textContent = "Creating Admin Account...";

        try {
            const response = await fetch("/api/v1/auth/register/", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    email: email,
                    phone: phone,
                    password: password,
                    password_confirm: passwordConfirm,
                    role: "ADMIN"
                })
            });

            let data = null;
            try { data = await response.json(); } catch (_) { data = null; }

            if (!response.ok) {
                throw new Error(getErrorMessage(data));
            }

            showSuccess("Administrator account created successfully! Redirecting to login...");
            setTimeout(() => {
                window.location.href = "/admin-portal/login/";
            }, 1200);

        } catch (error) {
            console.error("Admin registration error:", error);
            showError(error.message || "Unable to create administrator account. Please try again.");
        } finally {
            registerButton.disabled = false;
            registerButtonText.textContent = "Create Admin Account";
        }
    });
});
