import { gymApiFetch } from '/static/js/api.js';

document.addEventListener('DOMContentLoaded', async () => {
    const loading = document.getElementById('loading-state');
    const errorState = document.getElementById('error-state');
    const content = document.getElementById('dashboard-content');
    const greeting = document.getElementById('gym-display-name');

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

        // Owned gym
        const ownedGym = gyms.find(g => g.owner === user.id || g.owner?.id === user.id) || gyms[0];

        if (ownedGym) {
            greeting.textContent = ownedGym.name;
            document.getElementById('stat-gym-type').textContent = ownedGym.gym_type?.replace(/_/g, ' ') || 'Gym';
            document.getElementById('summary-location').textContent = `${ownedGym.address || ''}, ${ownedGym.city || ''}, ${ownedGym.state || ''}`.trim() || 'Not specified';
            document.getElementById('summary-contact').textContent = `${ownedGym.phone || ''} · ${ownedGym.email || ''}`.trim() || 'Not specified';

            const fac = Array.isArray(ownedGym.facilities) ? ownedGym.facilities.join(', ') : (ownedGym.facilities || 'None listed');
            document.getElementById('summary-facilities').textContent = fac || 'None listed';

            const verBadge = document.getElementById('stat-verification');
            if (ownedGym.is_verified) {
                verBadge.textContent = '✔ Verified';
                verBadge.style.color = '#16a34a';
            } else {
                verBadge.textContent = 'Unverified';
                verBadge.style.color = '#d97706';
            }

            // Fetch trainers count for this gym
            const trainersRes = await gymApiFetch(`/api/v1/gyms/${ownedGym.id}/trainers/`);
            if (trainersRes && trainersRes.ok) {
                const tData = await trainersRes.json();
                const trainers = Array.isArray(tData) ? tData : (tData.results || []);
                document.getElementById('stat-trainers-count').textContent = trainers.length;
            }
        } else {
            document.getElementById('no-gym-alert').hidden = false;
        }

    } catch (err) {
        loading.hidden = true;
        errorState.hidden = false;
        errorState.textContent = err.message || "Failed to load gym dashboard.";
    }
});
