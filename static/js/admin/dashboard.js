import { adminApiFetch } from '/static/js/api.js';

document.addEventListener('DOMContentLoaded', async () => {
    const loading = document.getElementById('loading-state');
    const errorState = document.getElementById('error-state');
    const content = document.getElementById('dashboard-content');

    try {
        const [gymsRes, trainersRes, postsRes, plansRes] = await Promise.all([
            adminApiFetch('/api/v1/gyms/'),
            adminApiFetch('/api/v1/trainers/'),
            adminApiFetch('/api/v1/feed/posts/'),
            adminApiFetch('/api/v1/memberships/plans/')
        ]);

        loading.hidden = true;
        content.hidden = false;

        if (gymsRes && gymsRes.ok) {
            const gData = await gymsRes.json();
            const gyms = Array.isArray(gData) ? gData : (gData.results || []);
            document.getElementById('stat-total-gyms').textContent = gyms.length;
            const verifiedGyms = gyms.filter(g => g.is_verified).length;
            document.getElementById('stat-verified-gyms').textContent = verifiedGyms;
        }

        if (trainersRes && trainersRes.ok) {
            const tData = await trainersRes.json();
            const trainers = Array.isArray(tData) ? tData : (tData.results || []);
            document.getElementById('stat-total-trainers').textContent = trainers.length;
            const verifiedTrainers = trainers.filter(t => t.is_verified).length;
            document.getElementById('stat-verified-trainers').textContent = verifiedTrainers;
        }

        if (postsRes && postsRes.ok) {
            const pData = await postsRes.json();
            const posts = Array.isArray(pData) ? pData : (pData.results || []);
            document.getElementById('stat-total-posts').textContent = posts.length;
        }

        if (plansRes && plansRes.ok) {
            const plData = await plansRes.json();
            const plans = Array.isArray(plData) ? plData : (plData.results || []);
            document.getElementById('stat-total-plans').textContent = plans.length;
        }

    } catch (err) {
        loading.hidden = true;
        errorState.hidden = false;
        errorState.textContent = err.message || "Failed to load admin metrics.";
    }
});
