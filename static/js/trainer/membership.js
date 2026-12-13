import { trainerApiFetch } from '/static/js/api.js';

document.addEventListener('DOMContentLoaded', async () => {
    const loading = document.getElementById('loading-state');
    const content = document.getElementById('membership-content');
    const errorState = document.getElementById('error-state');

    try {
        const [plansRes, myRes] = await Promise.all([
            trainerApiFetch('/api/v1/memberships/plans/'),
            trainerApiFetch('/api/v1/memberships/')
        ]);

        if (!plansRes) return;
        if (!plansRes.ok) throw new Error("Failed to load membership plans.");

        const plansData = await plansRes.json();
        const plans = Array.isArray(plansData) ? plansData : (plansData.results || []);
        let hasCurrentMembership = false;

        loading.hidden = true;
        content.hidden = false;

        // Check active membership
        if (myRes && myRes.ok) {
            const myData = await myRes.json();
            const memberships = Array.isArray(myData) ? myData : (myData.results || []);
            const active = memberships.find(m => m.is_current);
            if (active) {
                hasCurrentMembership = true;
                document.getElementById('active-membership').hidden = false;
                document.getElementById('active-membership-info').innerHTML = `
                    <p style="margin:0 0 .25rem;font-size:1.1rem"><strong>${active.plan?.name || 'Platform Pro'}</strong></p>
                    <p style="margin:0;font-size:.875rem;color:#065f46">Active through: <strong>${active.end_date}</strong></p>
                `;
            }
        }

        const grid = document.getElementById('plans-grid');
        if (plans.length === 0) {
            grid.innerHTML = '<p style="color:var(--gray-500)">No platform membership plans available.</p>';
            return;
        }

        plans.forEach(plan => {
            const card = document.createElement('div');
            card.style.cssText = 'background:#fff;border:1px solid var(--gray-200);border-radius:12px;padding:1.5rem;display:flex;flex-direction:column;gap:1rem';
            card.innerHTML = `
                <div>
                    <h3 style="margin:0 0 .5rem">${plan.name}</h3>
                    <p style="margin:0;font-size:.875rem;color:var(--gray-600);min-height:40px">${plan.description || ''}</p>
                </div>
                <div style="font-size:1.75rem;font-weight:700">₹${plan.price} <span style="font-size:.875rem;font-weight:400;color:var(--gray-500)">/ ${plan.duration_months} month(s)</span></div>
                <button data-plan="${plan.id}" ${hasCurrentMembership ? 'disabled' : ''} style="background:var(--gray-900);color:#fff;border:none;padding:.75rem;border-radius:8px;cursor:${hasCurrentMembership ? 'not-allowed' : 'pointer'};font-weight:600;margin-top:auto;opacity:${hasCurrentMembership ? '.55' : '1'}">${hasCurrentMembership ? 'Membership active' : 'Buy membership'}</button>
            `;
            grid.appendChild(card);
        });

        grid.querySelectorAll('[data-plan]').forEach(btn => {
            btn.addEventListener('click', async () => {
                btn.disabled = true;
                btn.textContent = 'Processing...';
                const paymentResponse = await trainerApiFetch('/api/v1/payments/', {
                    method: 'POST',
                    body: JSON.stringify({ membership_plan: btn.dataset.plan })
                });
                if (paymentResponse?.ok) {
                    const payment = await paymentResponse.json();
                    const completionResponse = await trainerApiFetch(
                        `/api/v1/payments/${payment.id}/success/`,
                        { method: 'POST' }
                    );
                    if (completionResponse?.ok) {
                        window.location.reload();
                        return;
                    }
                }

                btn.disabled = false;
                btn.textContent = 'Buy membership';
                alert('Could not complete membership purchase. Please try again.');
            });
        });

    } catch (err) {
        loading.hidden = true;
        errorState.hidden = false;
        errorState.textContent = err.message || "Failed to load membership.";
    }
});
