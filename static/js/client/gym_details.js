import { apiFetch } from '/static/js/api.js';

document.addEventListener('DOMContentLoaded', async () => {
    const loading = document.getElementById('loading-state');
    const errorState = document.getElementById('error-state');
    const content = document.getElementById('gym-content');

    const [gymRes, trainersRes] = await Promise.all([
        apiFetch(`/api/v1/gyms/${GYM_ID}/`),
        apiFetch(`/api/v1/gyms/${GYM_ID}/trainers/`),
    ]);

    if (!gymRes) return;
    loading.hidden = true;
    if (!gymRes.ok) { errorState.hidden = false; errorState.textContent = 'Gym not found.'; return; }

    const gym = await gymRes.json();
    content.hidden = false;

    const photo = document.getElementById('gym-photo');
    if (gym.profile_photo || gym.image) { photo.src = gym.profile_photo || gym.image; } else { photo.style.display = 'none'; }
    document.getElementById('gym-name').textContent = gym.name;
    document.getElementById('gym-type').textContent = gym.gym_type || '';
    document.getElementById('gym-location').textContent = '📍 ' + (gym.location || 'Not specified');
    document.getElementById('gym-description').textContent = gym.description || '';
    if (gym.is_verified) document.getElementById('gym-verified').hidden = false;

    const trainersDiv = document.getElementById('gym-trainers');
    if (trainersRes && trainersRes.ok) {
        const tData = await trainersRes.json();
        const trainers = Array.isArray(tData) ? tData : (tData.results || []);
        if (trainers.length === 0) {
            trainersDiv.innerHTML = '<p style="color:var(--gray-500)">No trainers listed at this gym.</p>';
        } else {
            trainers.forEach(t => {
                const card = document.createElement('div');
                card.style.cssText = 'background:#fff;border:1px solid var(--gray-200);border-radius:12px;padding:1.25rem;display:flex;flex-direction:column;gap:.75rem';
                card.innerHTML = `
                    <strong>${t.trainer?.name || t.trainer?.email || 'Trainer'}</strong>
                    <a href="/clients/trainers/${t.trainer?.id || t.id}/" style="background:var(--gray-900);color:#fff;padding:.5rem 1rem;border-radius:8px;text-decoration:none;font-size:.875rem;text-align:center">View Profile</a>
                `;
                trainersDiv.appendChild(card);
            });
        }
    } else {
        trainersDiv.innerHTML = '<p style="color:var(--gray-500)">Could not load trainers.</p>';
    }
});
