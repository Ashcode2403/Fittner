document.addEventListener("DOMContentLoaded", () => {
    loadClientProfile();
    document.getElementById("client-complete-profile-form")?.addEventListener("submit", saveClientProfile);
});


const API_URL = "/api/v1/clients/profile/";


function getAccessToken() {
    return localStorage.getItem("access_token") ||
        sessionStorage.getItem("access_token");
}


async function loadClientProfile() {

    const token = getAccessToken();

    if (!token) {
        window.location.href = "/client/login/";
        return;
    }

    try {

        const response = await fetch(API_URL, {
            method: "GET",
            headers: {
                "Authorization": `Bearer ${token}`,
                "Content-Type": "application/json"
            }
        });

        if (response.status === 401) {
            handleAuthenticationError();
            return;
        }

        const data = await response.json();

        if (!response.ok) {
            throw new Error(
                data.detail ||
                data.error ||
                "Unable to load profile."
            );
        }

        renderProfile(data);

    } catch (error) {

        console.error("Profile loading error:", error);

        showProfileError(error.message);
    }
}


function renderProfile(data) {
    const fullName = [data.first_name, data.last_name].filter(Boolean).join(" ");

    const formValues = {
        "complete-full-name": fullName,
        "complete-username": data.username,
        "complete-location": data.location,
        "complete-fitness-goal": data.fitness_goal,
        "complete-gender": data.gender,
        "complete-bio": data.bio,
    };
    Object.entries(formValues).forEach(([id, value]) => {
        const field = document.getElementById(id);
        if (field && value) field.value = value;
    });

    /*
     * Backend ClientProfile fields:
     *
     * user
     * photo
     * bio
     * date_of_birth
     * gender
     * location
     * fitness_goal
     * created_at
     * updated_at
     */


    // --------------------------------
    // Name
    // --------------------------------

    const profileName =
        document.getElementById("profileName");

    if (profileName) {

        /*
         * Current User model does not have a
         * dedicated full_name field in the
         * ClientProfile.
         *
         * Therefore use the available user
         * information without inventing data.
         */

        profileName.textContent =
            fullName || data.username || data.email || "Fittner Client";
    }


    // --------------------------------
    // Location
    // --------------------------------

    const location =
        document.getElementById("profileLocation");

    if (location) {

        location.textContent =
            data.location ||
            "Location not added";
    }


    // --------------------------------
    // Member Since
    // --------------------------------

    const memberSince =
        document.getElementById("profileMemberSince");

    if (memberSince) {

        const createdAt =
            data.created_at ||
            data.user_created_at;

        if (createdAt) {

            const date =
                new Date(createdAt);

            memberSince.textContent =
                `Member since ${date.toLocaleDateString(
                    "en-US",
                    {
                        month: "short",
                        year: "numeric"
                    }
                )}`;

        } else {

            memberSince.textContent =
                "Member since —";
        }
    }


    // --------------------------------
    // Bio
    // --------------------------------

    const bio =
        document.getElementById("profileBio");

    if (bio) {

        bio.textContent =
            data.bio ||
            "No bio added yet.";
    }


    // --------------------------------
    // Fitness Goal
    // --------------------------------

    renderFitnessGoals(
        data.fitness_goal
    );


    // --------------------------------
    // Profile Photo
    // --------------------------------

    const avatar =
        document.getElementById("profileAvatar");

    if (avatar && data.profile_photo) {

        avatar.src =
            normalizeMediaUrl(data.profile_photo);

    }
}


function renderFitnessGoals(goal) {

    const container =
        document.getElementById("fitnessGoals");

    if (!container) {
        return;
    }

    container.innerHTML = "";

    if (!goal) {

        const chip =
            document.createElement("span");

        chip.className = "goal-chip";
        chip.textContent =
            "No goals added";

        container.appendChild(chip);

        return;
    }


    /*
     * The current backend model contains
     * one fitness_goal field.
     *
     * If later the model becomes a list,
     * this function can support multiple
     * goals without changing the CSS.
     */

    const goals =
        Array.isArray(goal)
            ? goal
            : [goal];


    goals.forEach((item) => {

        if (!item) {
            return;
        }

        const chip =
            document.createElement("span");

        chip.className =
            "goal-chip";

        chip.textContent =
            formatGoal(item);

        container.appendChild(chip);
    });
}


function formatGoal(goal) {

    return String(goal)
        .replace(/_/g, " ")
        .replace(/\b\w/g, char =>
            char.toUpperCase()
        );
}


function normalizeMediaUrl(url) {

    if (!url) {
        return "";
    }

    if (
        url.startsWith("http://") ||
        url.startsWith("https://")
    ) {
        return url;
    }

    return url;
}


function handleAuthenticationError() {

    localStorage.removeItem("access_token");
    localStorage.removeItem("refresh_token");
    sessionStorage.removeItem("access_token");
    sessionStorage.removeItem("refresh_token");

    window.location.href =
        "/client/login/";
}


function showProfileError(message) {

    const bio =
        document.getElementById("profileBio");

    if (bio) {

        bio.textContent =
            message ||
            "Unable to load your profile.";
    }
}

async function saveClientProfile(event) {
    event.preventDefault();
    const form = event.currentTarget;
    if (!form.reportValidity()) return;

    const status = document.getElementById("complete-profile-status");
    const submitButton = form.querySelector("button[type='submit']");
    const token = getAccessToken();
    const fullNameParts = document.getElementById("complete-full-name").value.trim().split(/\s+/);
    const firstName = fullNameParts.shift() || "";
    const lastName = fullNameParts.join(" ");
    submitButton.disabled = true;
    status.hidden = false;
    status.textContent = "Saving profile...";

    try {
        const response = await fetch(API_URL, {
            method: "PATCH",
            headers: {
                Authorization: `Bearer ${token}`,
                "Content-Type": "application/json",
            },
            body: JSON.stringify({
                first_name: firstName,
                last_name: lastName,
                username: document.getElementById("complete-username").value.trim() || null,
                location: document.getElementById("complete-location").value.trim(),
                fitness_goal: document.getElementById("complete-fitness-goal").value.trim(),
                gender: document.getElementById("complete-gender").value,
                bio: document.getElementById("complete-bio").value.trim(),
            }),
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "Unable to save your profile.");
        renderProfile(data);
        status.textContent = "Profile saved. Your profile is complete.";
    } catch (error) {
        status.textContent = error instanceof Error ? error.message : "Unable to save your profile.";
    } finally {
        submitButton.disabled = false;
    }
}