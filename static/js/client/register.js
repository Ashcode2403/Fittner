document.addEventListener("DOMContentLoaded", () => {

    const registerForm = document.getElementById("registerForm");

    if (!registerForm) {
        return;
    }


    const emailInput = document.getElementById("email");
    const phoneInput = document.getElementById("phone");
    const passwordInput = document.getElementById("password");
    const passwordConfirmInput = document.getElementById("password_confirm");
    const termsInput = document.getElementById("terms");

    const registerButton = document.getElementById("registerButton");
    const registerButtonText = document.getElementById("registerButtonText");

    const registerError = document.getElementById("registerError");
    const registerSuccess = document.getElementById("registerSuccess");


    /*
    |--------------------------------------------------------------------------
    | Helper: Show Error
    |--------------------------------------------------------------------------
    */

    function showError(message) {

        registerSuccess.style.display = "none";
        registerSuccess.textContent = "";

        registerError.textContent = message;
        registerError.style.display = "block";
    }


    /*
    |--------------------------------------------------------------------------
    | Helper: Show Success
    |--------------------------------------------------------------------------
    */

    function showSuccess(message) {

        registerError.style.display = "none";
        registerError.textContent = "";

        registerSuccess.textContent = message;
        registerSuccess.style.display = "block";
    }


    /*
    |--------------------------------------------------------------------------
    | Helper: Clear Messages
    |--------------------------------------------------------------------------
    */

    function clearMessages() {

        registerError.style.display = "none";
        registerError.textContent = "";

        registerSuccess.style.display = "none";
        registerSuccess.textContent = "";
    }


    /*
    |--------------------------------------------------------------------------
    | Helper: Format DRF Error
    |--------------------------------------------------------------------------
    */

    function getErrorMessage(data) {

        if (!data) {
            return "Registration failed. Please try again.";
        }


        /*
        | detail
        */

        if (typeof data.detail === "string") {
            return data.detail;
        }


        /*
        | error
        */

        if (typeof data.error === "string") {
            return data.error;
        }


        /*
        | Non-field errors
        */

        if (Array.isArray(data.non_field_errors)) {
            return data.non_field_errors.join(" ");
        }


        /*
        | Field errors
        */

        const fields = [
            "email",
            "phone",
            "password",
            "password_confirm"
        ];


        for (const field of fields) {

            if (data[field]) {

                if (Array.isArray(data[field])) {
                    return data[field].join(" ");
                }

                if (typeof data[field] === "string") {
                    return data[field];
                }
            }
        }


        /*
        | Generic DRF fallback
        */

        for (const key in data) {

            if (Array.isArray(data[key])) {

                return data[key].join(" ");
            }

            if (typeof data[key] === "string") {

                return data[key];
            }
        }


        return "Registration failed. Please check your details.";
    }


    /*
    |--------------------------------------------------------------------------
    | Password Toggle
    |--------------------------------------------------------------------------
    */

    const passwordToggleButtons =
        document.querySelectorAll(".toggle-pw");


    passwordToggleButtons.forEach((button) => {

        button.addEventListener("click", () => {

            const targetId = button.dataset.target;

            const input = document.getElementById(targetId);

            if (!input) {
                return;
            }


            if (input.type === "password") {

                input.type = "text";

                button.setAttribute(
                    "aria-label",
                    "Hide password"
                );

            } else {

                input.type = "password";

                button.setAttribute(
                    "aria-label",
                    "Show password"
                );
            }

        });

    });


    /*
    |--------------------------------------------------------------------------
    | Form Submit
    |--------------------------------------------------------------------------
    */

    registerForm.addEventListener("submit", async (event) => {

        event.preventDefault();

        clearMessages();


        const email = emailInput.value.trim();
        const phone = phoneInput.value.trim();
        const password = passwordInput.value;
        const passwordConfirm = passwordConfirmInput.value;


        /*
        |--------------------------------------------------------------------------
        | Frontend Validation
        |--------------------------------------------------------------------------
        */

        if (!email) {

            showError("Please enter your email address.");

            emailInput.focus();

            return;
        }


        if (!phone) {

            showError("Please enter your phone number.");

            phoneInput.focus();

            return;
        }


        if (!password) {

            showError("Please create a password.");

            passwordInput.focus();

            return;
        }


        if (!passwordConfirm) {

            showError("Please confirm your password.");

            passwordConfirmInput.focus();

            return;
        }


        if (password !== passwordConfirm) {

            showError("Passwords do not match.");

            passwordConfirmInput.focus();

            return;
        }


        if (!termsInput.checked) {

            showError(
                "Please agree to the Terms of Service and Privacy Policy."
            );

            termsInput.focus();

            return;
        }


        /*
        |--------------------------------------------------------------------------
        | Disable Button
        |--------------------------------------------------------------------------
        */

        registerButton.disabled = true;

        registerButtonText.textContent = "Creating Account...";


        try {

            /*
            |--------------------------------------------------------------------------
            | API Request
            |--------------------------------------------------------------------------
            */

            const response = await fetch(
                "/api/v1/auth/register/",
                {
                    method: "POST",

                    headers: {
                        "Content-Type": "application/json"
                    },

                    body: JSON.stringify({
                        email: email,
                        phone: phone,
                        password: password,
                        password_confirm: passwordConfirm
                    })
                }
            );


            /*
            |--------------------------------------------------------------------------
            | Parse Response
            |--------------------------------------------------------------------------
            */

            let data = null;

            try {

                data = await response.json();

            } catch (error) {

                data = null;
            }


            /*
            |--------------------------------------------------------------------------
            | Handle API Error
            |--------------------------------------------------------------------------
            */

            if (!response.ok) {

                throw new Error(
                    getErrorMessage(data)
                );
            }


            /*
            |--------------------------------------------------------------------------
            | Registration Successful
            |--------------------------------------------------------------------------
            */

            showSuccess(
                "Account created successfully. Redirecting to login..."
            );


            /*
            |--------------------------------------------------------------------------
            | Redirect
            |--------------------------------------------------------------------------
            */

            setTimeout(() => {

                window.location.href =
                    "/client/login/";

            }, 1200);


        } catch (error) {

            console.error(
                "Client registration error:",
                error
            );


            showError(
                error.message ||
                "Unable to create your account. Please try again."
            );


        } finally {

            registerButton.disabled = false;

            registerButtonText.textContent =
                "Create Account";

        }

    });

});