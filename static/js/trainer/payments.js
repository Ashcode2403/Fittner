import { trainerApiFetch } from '/static/js/api.js';

document.addEventListener('DOMContentLoaded', async () => {
    const loading = document.getElementById('loading-state');
    const content = document.getElementById('payments-content');
    const errorState = document.getElementById('error-state');
    const body = document.getElementById('payments-body');
    const emptyMsg = document.getElementById('empty-msg');

    try {
        const res = await trainerApiFetch('/api/v1/payments/');
        if (!res) return;
        if (!res.ok) throw new Error("Could not load payment records.");

        const data = await res.json();
        const payments = Array.isArray(data) ? data : (data.results || []);

        loading.hidden = true;
        content.hidden = false;

        const STATUS = {
            SUCCESS: { bg: '#d1fae5', color: '#065f46' },
            PENDING: { bg: '#fef3c7', color: '#92400e' },
            FAILED:  { bg: '#fee2e2', color: '#b91c1c' }
        };

        if (payments.length === 0) {
            emptyMsg.hidden = false;
            return;
        }

        payments.forEach(p => {
            const tr = document.createElement('tr');
            tr.style.borderBottom = '1px solid var(--gray-100)';
            const style = STATUS[p.status] || STATUS.PENDING;
            const bookingId = p.booking?.id || p.booking || '—';

            tr.innerHTML = `
                <td style="padding:.875rem 1rem;font-size:.875rem">${p.created_at?.split('T')[0] || ''}</td>
                <td style="padding:.875rem 1rem;font-size:.875rem"><a href="/trainer/bookings/${bookingId}/" style="color:var(--gray-900);font-weight:500">Booking #${bookingId}</a></td>
                <td style="padding:.875rem 1rem;font-size:.875rem;font-weight:600">$${p.amount}</td>
                <td style="padding:.875rem 1rem;font-size:.875rem">${p.payment_method || '—'}</td>
                <td style="padding:.875rem 1rem"><span style="background:${style.bg};color:${style.color};padding:.2rem .6rem;border-radius:999px;font-size:.75rem;font-weight:600">${p.status}</span></td>
                <td style="padding:.875rem 1rem;font-size:.75rem;color:var(--gray-500)">${p.transaction_id || '—'}</td>
            `;
            body.appendChild(tr);
        });

    } catch (err) {
        loading.hidden = true;
        errorState.hidden = false;
        errorState.textContent = err.message || "Failed to load payments.";
    }
});
