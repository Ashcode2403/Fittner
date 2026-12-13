import { apiFetch } from '/static/js/api.js';

document.addEventListener('DOMContentLoaded', async () => {
    const loading = document.getElementById('loading-state');
    const grid = document.getElementById('gym-grid');
    const errorState = document.getElementById('error-state');

    try {
        const res = await apiFetch('/api/v1/gyms/');
        if (!res) return;
        loading.hidden = true;
        if (!res.ok) {
            errorState.hidden = false;
            errorState.textContent = 'Failed to load gyms.';
            return;
        }

        const data = await res.json();
        const gyms = Array.isArray(data) ? data : (data.results || []);

        if (gyms.length === 0) {
            grid.innerHTML = '<p style="grid-column:1/-1;text-align:center;color:var(--gray-500)">No gyms available yet.</p>';
            return;
        }

        gyms.forEach(gym => {
            const card = document.createElement('div');
            card.style.cssText = 'background:#fff;border:1px solid var(--gray-200);border-radius:12px;padding:1.5rem;display:flex;flex-direction:column;gap:1rem';
            const verified = gym.is_verified ? '<span style="background:#d1fae5;color:#065f46;padding:.2rem .5rem;border-radius:999px;font-size:.75rem;font-weight:600">✔ Verified</span>' : '';
            card.innerHTML = `
                <div>
                    <h3 style="margin:0 0 .25rem">${gym.name} ${verified}</h3>
                    <p style="margin:0;font-size:.875rem;color:var(--gray-600)">${gym.gym_type || ''} · ${gym.location || ''}</p>
                </div>
                <p style="margin:0;font-size:.875rem;color:var(--gray-700);line-height:1.5">${(gym.description || '').slice(0, 120)}${gym.description?.length > 120 ? '...' : ''}</p>
                <a href="/clients/gyms/${gym.id}/" style="background:var(--gray-900);color:#fff;padding:.75rem;border-radius:8px;text-decoration:none;font-weight:500;text-align:center;margin-top:auto">View Details</a>
            `;
            grid.appendChild(card);
        });
    } catch (_) {
        loading.hidden = true;
        errorState.hidden = false;
        errorState.textContent = 'Failed to load gyms.';
    }
});
