import { apiFetch } from '/static/js/api.js';

document.addEventListener('DOMContentLoaded', async () => {
    const loading = document.getElementById('loading-state');
    const content = document.getElementById('invoices-content');
    const errorState = document.getElementById('error-state');
    const list = document.getElementById('invoices-list');

    const res = await apiFetch('/api/v1/invoices/');
    if (!res) return;
    loading.hidden = true;
    if (!res.ok) { errorState.hidden = false; errorState.textContent = 'Failed to load invoices.'; return; }

    const data = await res.json();
    const invoices = Array.isArray(data) ? data : (data.results || []);
    content.hidden = false;

    if (invoices.length === 0) { document.getElementById('empty-msg').hidden = false; return; }

    const STATUS = { PAID: '#d1fae5;color:#065f46', UNPAID: '#fef3c7;color:#92400e', CANCELLED: '#f3f4f6;color:#6b7280' };
    invoices.forEach(inv => {
        const badge = STATUS[inv.status] || STATUS.UNPAID;
        const card = document.createElement('div');
        card.style.cssText = 'background:#fff;border:1px solid var(--gray-200);border-radius:12px;padding:1.25rem;margin-bottom:.75rem;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:1rem';
        card.innerHTML = `
            <div>
                <div style="font-weight:600;margin-bottom:.25rem">Invoice #${inv.invoice_number || inv.id}</div>
                <div style="font-size:.875rem;color:var(--gray-600)">${inv.issue_date || ''} · Booking #${inv.booking?.id || inv.booking}</div>
            </div>
            <div style="display:flex;align-items:center;gap:.75rem">
                <strong>$${inv.amount}</strong>
                <span style="background:${badge};padding:.2rem .6rem;border-radius:999px;font-size:.75rem;font-weight:600">${inv.status}</span>
                <a href="/clients/invoices/${inv.id}/" style="background:var(--gray-900);color:#fff;padding:.5rem 1rem;border-radius:8px;text-decoration:none;font-size:.875rem;font-weight:500">View</a>
            </div>
        `;
        list.appendChild(card);
    });
});
