import { apiFetch } from '/static/js/api.js';

document.addEventListener('DOMContentLoaded', async () => {
    const loading = document.getElementById('loading-state');
    const content = document.getElementById('invoice-content');
    const errorState = document.getElementById('error-state');

    const res = await apiFetch(`/api/v1/invoices/${INVOICE_ID}/`);
    if (!res) return;
    loading.hidden = true;
    if (!res.ok) { errorState.hidden = false; errorState.textContent = 'Invoice not found.'; return; }

    const inv = await res.json();
    content.hidden = false;
    document.getElementById('invoice-number').textContent = `Invoice #${inv.invoice_number || inv.id}`;
    document.getElementById('invoice-date').textContent = inv.issue_date || '';
    document.getElementById('invoice-total').textContent = `$${inv.amount}`;

    const rows = document.getElementById('invoice-rows');
    rows.innerHTML = `
        <div style="display:flex;justify-content:space-between;padding:.5rem 0;font-size:.875rem;border-bottom:1px solid var(--gray-100)"><span style="color:var(--gray-500)">Booking</span><span>#${inv.booking?.id || inv.booking}</span></div>
        <div style="display:flex;justify-content:space-between;padding:.5rem 0;font-size:.875rem;border-bottom:1px solid var(--gray-100)"><span style="color:var(--gray-500)">Status</span><span>${inv.status}</span></div>
        <div style="display:flex;justify-content:space-between;padding:.5rem 0;font-size:.875rem"><span style="color:var(--gray-500)">Issue Date</span><span>${inv.issue_date || '—'}</span></div>
    `;
});
