import { apiFetch } from '/static/js/api.js';

document.addEventListener('DOMContentLoaded', async () => {
    const loading = document.getElementById('loading-state');
    const errorState = document.getElementById('error-state');
    const content = document.getElementById('checkout-content');

    const res = await apiFetch(`/api/v1/bookings/${BOOKING_ID}/`);
    if (!res) return;
    loading.hidden = true;
    if (!res.ok) { errorState.hidden = false; errorState.textContent = 'Booking not found.'; return; }

    const b = await res.json();
    content.hidden = false;

    const trainerName = b.trainer?.name || b.trainer?.email || `Trainer #${b.trainer?.id}`;
    const svcName = b.service?.name || `Service #${b.service?.id}`;
    document.getElementById('summary-rows').innerHTML = `
        <div style="display:flex;justify-content:space-between;padding:.75rem 0;border-bottom:1px solid var(--gray-200);font-size:.875rem"><span style="color:var(--gray-500)">Trainer</span><span>${trainerName}</span></div>
        <div style="display:flex;justify-content:space-between;padding:.75rem 0;border-bottom:1px solid var(--gray-200);font-size:.875rem"><span style="color:var(--gray-500)">Service</span><span>${svcName}</span></div>
        <div style="display:flex;justify-content:space-between;padding:.75rem 0;border-bottom:1px solid var(--gray-200);font-size:.875rem"><span style="color:var(--gray-500)">Date</span><span>${b.booking_date}</span></div>
        <div style="display:flex;justify-content:space-between;padding:.75rem 0;border-bottom:1px solid var(--gray-200);font-size:.875rem"><span style="color:var(--gray-500)">Time</span><span>${b.start_time} – ${b.end_time}</span></div>
        <div style="display:flex;justify-content:space-between;padding:.875rem 0;font-weight:600"><span>Total</span><span>$${b.price}</span></div>
    `;

    document.getElementById('pay-cash-btn').addEventListener('click', async () => {
        const btn = document.getElementById('pay-cash-btn');
        btn.disabled = true;
        btn.textContent = 'Processing...';
        const r = await apiFetch('/api/v1/payments/', {
            method: 'POST',
            body: JSON.stringify({ booking: BOOKING_ID, amount: b.price, payment_method: 'CASH' }),
        });
        if (r && r.ok) {
            document.getElementById('checkout-content').querySelector('div:last-child').hidden = true;
            document.getElementById('success-msg').hidden = false;
        } else {
            const err = r ? await r.json().catch(() => ({})) : {};
            document.getElementById('pay-error').textContent = Object.values(err).flat().join(' ') || 'Payment failed.';
            btn.disabled = false;
            btn.textContent = 'Confirm (Cash Payment)';
        }
    });
});
