import { apiFetch } from '/static/js/api.js';

document.addEventListener('DOMContentLoaded', async () => {
    const loading = document.getElementById('loading-state');
    const content = document.getElementById('payments-content');
    const errorState = document.getElementById('error-state');
    const body = document.getElementById('payments-body');

    const res = await apiFetch('/api/v1/payments/');
    if (!res) return;
    loading.hidden = true;
    if (!res.ok) { errorState.hidden = false; errorState.textContent = 'Failed to load payments.'; return; }

    const data = await res.json();
    const payments = Array.isArray(data) ? data : (data.results || []);
    content.hidden = false;

    const STATUS = { SUCCESS: '#d1fae5;color:#065f46', PENDING: '#fef3c7;color:#92400e', FAILED: '#fee2e2;color:#b91c1c' };
    if (payments.length === 0) { document.getElementById('empty-msg').hidden = false; return; }

    payments.forEach(p => {
        const tr = document.createElement('tr');
        tr.style.borderTop = '1px solid var(--gray-100)';
        const badge = STATUS[p.status] || STATUS.PENDING;
        tr.innerHTML = `
            <td style="padding:.875rem 1rem;font-size:.875rem">${p.created_at?.split('T')[0] || ''}</td>
            <td style="padding:.875rem 1rem;font-size:.875rem"><a href="/clients/bookings/${p.booking?.id || p.booking}/" style="color:var(--gray-700)">Booking #${p.booking?.id || p.booking}</a></td>
            <td style="padding:.875rem 1rem;font-size:.875rem;font-weight:600">$${p.amount}</td>
            <td style="padding:.875rem 1rem;font-size:.875rem">${p.payment_method || '—'}</td>
            <td style="padding:.875rem 1rem"><span style="background:${badge};padding:.2rem .6rem;border-radius:999px;font-size:.75rem;font-weight:600">${p.status}</span></td>
            <td style="padding:.875rem 1rem;font-size:.75rem;color:var(--gray-500)">${p.transaction_id || '—'}</td>
        `;
        body.appendChild(tr);
    });
});
