import { gymApiFetch, getToken } from '/static/js/api.js';

document.addEventListener('DOMContentLoaded', async () => {
    const loading = document.getElementById('loading-state');
    const errorState = document.getElementById('error-state');
    const content = document.getElementById('gym-profile-content');
    const form = document.getElementById('gymProfileForm');
    const statusDiv = document.getElementById('save-status');
    const imagePreview = document.getElementById('gym-image-preview');
    const photoInput = document.getElementById('gym-photo-input');

    let currentGymId = null;

    photoInput.addEventListener('change', (e) => {
        const file = e.target.files[0];
        if (file) {
            const reader = new FileReader();
            reader.onload = (ev) => { imagePreview.src = ev.target.result; };
            reader.readAsDataURL(file);
        }
    });

    try {
        const [meRes, gymsRes] = await Promise.all([
            gymApiFetch('/api/v1/auth/me/'),
            gymApiFetch('/api/v1/gyms/')
        ]);

        if (!meRes || !gymsRes) return;

        const user = meRes.ok ? await meRes.json() : {};
        const gymsData = gymsRes.ok ? await gymsRes.json() : [];
        const gyms = Array.isArray(gymsData) ? gymsData : (gymsData.results || []);

        loading.hidden = true;
        content.hidden = false;

        const ownedGym = gyms.find(g => g.owner === user.id || g.owner?.id === user.id);

        if (ownedGym) {
            currentGymId = ownedGym.id;
            document.getElementById('gym-id').value = ownedGym.id;
            document.getElementById('gym-name').value = ownedGym.name || '';
            document.getElementById('gym-type').value = ownedGym.gym_type || 'GYM';
            document.getElementById('gym-desc').value = ownedGym.description || '';
            document.getElementById('gym-phone').value = ownedGym.phone || '';
            document.getElementById('gym-email').value = ownedGym.email || '';
            document.getElementById('gym-address').value = ownedGym.address || '';
            document.getElementById('gym-city').value = ownedGym.city || '';
            document.getElementById('gym-state').value = ownedGym.state || '';
            document.getElementById('gym-postal').value = ownedGym.postal_code || '';

            if (ownedGym.profile_image) {
                imagePreview.src = ownedGym.profile_image;
            }

            if (Array.isArray(ownedGym.facilities)) {
                document.getElementById('gym-facilities').value = ownedGym.facilities.join(', ');
            } else if (typeof ownedGym.facilities === 'string') {
                document.getElementById('gym-facilities').value = ownedGym.facilities;
            }
        }

    } catch (err) {
        loading.hidden = true;
        errorState.hidden = false;
        errorState.textContent = err.message || "Failed to load gym profile.";
    }

    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const btn = document.getElementById('btn-save-gym');
        btn.disabled = true;
        btn.textContent = 'Saving...';
        statusDiv.hidden = true;

        const facilitiesInput = document.getElementById('gym-facilities').value.trim();
        const facilitiesList = facilitiesInput ? facilitiesInput.split(',').map(s => s.trim()).filter(Boolean) : [];

        const payload = {
            name: document.getElementById('gym-name').value.trim(),
            gym_type: document.getElementById('gym-type').value,
            description: document.getElementById('gym-desc').value.trim(),
            phone: document.getElementById('gym-phone').value.trim(),
            email: document.getElementById('gym-email').value.trim(),
            address: document.getElementById('gym-address').value.trim(),
            city: document.getElementById('gym-city').value.trim(),
            state: document.getElementById('gym-state').value.trim(),
            postal_code: document.getElementById('gym-postal').value.trim(),
            facilities: facilitiesList
        };

        try {
            let res;
            if (currentGymId) {
                // Update
                res = await gymApiFetch(`/api/v1/gyms/${currentGymId}/`, {
                    method: 'PATCH',
                    body: JSON.stringify(payload)
                });
            } else {
                // Create
                res = await gymApiFetch('/api/v1/gyms/', {
                    method: 'POST',
                    body: JSON.stringify(payload)
                });
            }

            if (!res || !res.ok) {
                const errData = res ? await res.json().catch(() => ({})) : {};
                throw new Error(Object.values(errData).flat().join(" ") || "Failed to save gym profile.");
            }

            const savedGym = await res.json();
            currentGymId = savedGym.id;
            document.getElementById('gym-id').value = savedGym.id;

            // Photo upload if selected
            if (photoInput.files && photoInput.files[0]) {
                const formData = new FormData();
                formData.append('profile_image', photoInput.files[0]);
                const token = getToken();
                await fetch(`/api/v1/gyms/${currentGymId}/`, {
                    method: 'PATCH',
                    headers: { 'Authorization': `Bearer ${token}` },
                    body: formData
                });
            }

            statusDiv.hidden = false;
            statusDiv.style.color = '#16a34a';
            statusDiv.textContent = 'Gym profile saved successfully!';

        } catch (err) {
            statusDiv.hidden = false;
            statusDiv.style.color = '#ef4444';
            statusDiv.textContent = err.message || "An error occurred while saving.";
        } finally {
            btn.disabled = false;
            btn.textContent = 'Save Facility Profile';
        }
    });
});
