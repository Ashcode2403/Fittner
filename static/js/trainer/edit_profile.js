import { trainerApiFetch, getToken, getStorage } from '/static/js/api.js';

document.addEventListener('DOMContentLoaded', async () => {
    const loading = document.getElementById('loading-state');
    const errorState = document.getElementById('error-state');
    const content = document.getElementById('profile-content');
    const form = document.getElementById('trainerProfileForm');
    const statusDiv = document.getElementById('save-status');
    const avatarPreview = document.getElementById('profile-avatar-preview');
    const photoInput = document.getElementById('photo-input');

    photoInput.addEventListener('change', (e) => {
        const file = e.target.files[0];
        if (file) {
            const reader = new FileReader();
            reader.onload = (ev) => { avatarPreview.src = ev.target.result; };
            reader.readAsDataURL(file);
        }
    });

    try {
        const res = await trainerApiFetch('/api/v1/trainers/profile/');
        if (!res) return;
        if (!res.ok) throw new Error("Could not load trainer profile.");

        const profile = await res.json();
        loading.hidden = true;
        content.hidden = false;

        if (profile.profile_photo) {
            avatarPreview.src = profile.profile_photo;
        }
        document.getElementById('full_name').value = [
            profile.first_name,
            profile.last_name,
        ].filter(Boolean).join(' ');
        document.getElementById('username').value = profile.username || '';
        document.getElementById('bio').value = profile.bio || '';
        document.getElementById('location').value = profile.location || '';
        document.getElementById('gender').value = profile.gender || '';
        document.getElementById('years_of_experience').value = profile.years_of_experience ?? '';
        document.getElementById('consultation_fee').value = profile.consultation_fee ?? '';
        document.getElementById('date_of_birth').value = profile.date_of_birth || '';

    } catch (err) {
        loading.hidden = true;
        errorState.hidden = false;
        errorState.textContent = err.message || "Failed to load profile.";
    }

    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const saveBtn = document.getElementById('save-btn');
        saveBtn.disabled = true;
        saveBtn.textContent = 'Saving...';
        statusDiv.hidden = true;

        const nameParts = document.getElementById('full_name').value.trim().split(/\s+/);
        const firstName = nameParts.shift() || '';
        const lastName = nameParts.join(' ');
        const payload = {
            first_name: firstName,
            last_name: lastName,
            username: document.getElementById('username').value.trim() || null,
            bio: document.getElementById('bio').value.trim(),
            location: document.getElementById('location').value.trim(),
            gender: document.getElementById('gender').value || '',
            years_of_experience: document.getElementById('years_of_experience').value ? parseInt(document.getElementById('years_of_experience').value, 10) : 0,
            consultation_fee: document.getElementById('consultation_fee').value ? parseFloat(document.getElementById('consultation_fee').value) : "0.00",
            date_of_birth: document.getElementById('date_of_birth').value || null
        };

        try {
            // Save text fields
            const updateRes = await trainerApiFetch('/api/v1/trainers/profile/', {
                method: 'PATCH',
                body: JSON.stringify(payload)
            });

            if (!updateRes || !updateRes.ok) {
                const errData = updateRes ? await updateRes.json().catch(() => ({})) : {};
                throw new Error(Object.values(errData).flat().join(" ") || "Failed to update profile.");
            }

            // Save photo if selected
            if (photoInput.files && photoInput.files[0]) {
                const formData = new FormData();
                formData.append('profile_photo', photoInput.files[0]);
                const token = getToken();
                const photoRes = await fetch('/api/v1/trainers/profile/', {
                    method: 'PATCH',
                    headers: { 'Authorization': `Bearer ${token}` },
                    body: formData
                });
                if (!photoRes.ok) {
                    console.warn("Failed to upload photo.");
                }
            }

            // Refresh avatars and cached user identity
            try {
                const refreshed = await trainerApiFetch("/api/v1/auth/me/");
                if (refreshed && refreshed.ok) {
                    const u = await refreshed.json();
                    const s = getStorage();
                    if (s) s.setItem('current_user', JSON.stringify(u));
                    if (u.profile_photo) {
                        for (const avatar of [
                            document.getElementById("sidebar-avatar"),
                            document.getElementById("topbar-avatar"),
                        ]) {
                            if (avatar) {
                                avatar.innerHTML = `<img src="${u.profile_photo}" alt="" style="width: 100%; height: 100%; object-fit: cover; border-radius: inherit; display: block;">`;
                                avatar.style.background = 'transparent';
                            }
                        }
                    }
                }
            } catch (_) {}

            statusDiv.hidden = false;
            statusDiv.style.color = '#16a34a';
            statusDiv.textContent = 'Profile updated successfully!';

        } catch (err) {
            statusDiv.hidden = false;
            statusDiv.style.color = '#ef4444';
            statusDiv.textContent = err.message || "An error occurred while saving.";
        } finally {
            saveBtn.disabled = false;
            saveBtn.textContent = 'Save Changes';
        }
    });
});
