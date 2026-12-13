import { apiFetch } from '/static/js/api.js';

document.addEventListener('DOMContentLoaded', async () => {
    const loading = document.getElementById('loading-state');
    const content = document.getElementById('membership-content');
    const errorState = document.getElementById('error-state');

    const [plansRes, myRes] = await Promise.all([
        apiFetch('/api/v1/memberships/plans/'),
        apiFetch('/api/v1/memberships/'),
    ]);

    if (!plansRes) return;
    loading.hidden = true;
    if (!plansRes.ok) { errorState.hidden = false; errorState.textContent = 'Failed to load plans.'; return; }

    const plansData = await plansRes.json();
    const plans = Array.isArray(plansData) ? plansData : (plansData.results || []);
    content.hidden = false;

    // Active membership
    if (myRes && myRes.ok) {
        const myData = await myRes.json();
        const memberships = Array.isArray(myData) ? myData : (myData.results || []);
        const active = memberships.find(m => m.status === 'ACTIVE');
        if (active) {
            document.getElementById('active-membership').hidden = false;
            document.getElementById('active-membership-info').innerHTML = `
                <p><strong>${active.plan?.name || 'Plan'}</strong></p>
                <p style="font-size:.875rem;color:#065f46">Active until: ${active.end_date}</p>
            `;
        }
    }

    // Plans grid
    const grid = document.getElementById('plans-grid');
    if (plans.length === 0) { grid.innerHTML = '<p style="color:var(--gray-500)">No plans available.</p>'; return; }

    plans.forEach(plan => {
        const card = document.createElement('div');
        card.style.cssText = 'background:#fff;border:1px solid var(--gray-200);border-radius:12px;padding:1.5rem;display:flex;flex-direction:column;gap:1rem';
        card.innerHTML = `
            <h3 style="margin:0">${plan.name}</h3>
            <p style="margin:0;font-size:.875rem;color:var(--gray-600);flex:1">${plan.description || ''}</p>
            <div style="font-size:1.5rem;font-weight:700">$${plan.price} <span style="font-size:.875rem;font-weight:400;color:var(--gray-500)">/ ${plan.duration_days} days</span></div>
            <button data-plan="${plan.id}" style="background:var(--gray-900);color:#fff;border:none;padding:.875rem;border-radius:8px;cursor:pointer;font-weight:600">Subscribe</button>
        `;
        grid.appendChild(card);
    });

    grid.querySelectorAll('[data-plan]').forEach(btn => {
        btn.addEventListener('click', async () => {
            btn.disabled = true;
            btn.textContent = 'Processing...';
            const r = await apiFetch('/api/v1/memberships/', {
                method: 'POST',
                body: JSON.stringify({ plan: btn.dataset.plan }),
            });
            if (r && r.ok) {
                window.location.reload();
            } else {
                btn.disabled = false;
                btn.textContent = 'Subscribe';
                alert('Could not subscribe. Please try again.');
            }
        });
    });
});
