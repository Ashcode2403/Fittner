import { adminApiFetch } from '/static/js/api.js';

document.addEventListener('DOMContentLoaded', async () => {
    const loading = document.getElementById('loading-state');
    const errorState = document.getElementById('error-state');
    const content = document.getElementById('plans-content');
    const grid = document.getElementById('plans-grid');
    const empty = document.getElementById('empty-msg');

    try {
        const res = await adminApiFetch('/api/v1/memberships/plans/');
        if (!res) return;
        if (!res.ok) throw new Error("Could not load membership plans.");

        const data = await res.json();
        const plans = Array.isArray(data) ? data : (data.results || []);

        loading.hidden = true;
        content.hidden = false;

        if (plans.length === 0) {
            empty.hidden = false;
            return;
        }

        grid.innerHTML = plans.map(p => `
            <div style="background:#fff;border:1px solid var(--gray-200);border-radius:12px;padding:1.5rem;display:flex;flex-direction:column;gap:.75rem">
                <div style="display:flex;justify-content:space-between;align-items:flex-start">
                    <h4 style="margin:0;font-size:1.15rem">${p.name}</h4>
                    <span style="background:#d1fae5;color:#065f46;padding:.15rem .5rem;border-radius:999px;font-size:.7rem;font-weight:600">Active</span>
                </div>
                <p style="margin:0;font-size:.875rem;color:var(--gray-600);flex:1">${p.description || 'No description provided'}</p>
                <div style="font-size:1.5rem;font-weight:700">$${p.price} <span style="font-size:.875rem;font-weight:400;color:var(--gray-500)">/ ${p.duration_days} days</span></div>
            </div>
        `).join('');

    } catch (err) {
        loading.hidden = true;
        errorState.hidden = false;
        errorState.textContent = err.message || "Failed to load membership plans.";
    }
});
