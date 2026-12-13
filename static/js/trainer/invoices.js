import { trainerApiFetch } from '/static/js/api.js';

document.addEventListener('DOMContentLoaded', async () => {
    const loading = document.getElementById('loading-state');
    const content = document.getElementById('invoices-content');
    const errorState = document.getElementById('error-state');
    const list = document.getElementById('invoices-list');
    const emptyMsg = document.getElementById('empty-msg');

    try {
        const res = await trainerApiFetch('/api/v1/invoices/');
        if (!res) return;
        if (!res.ok) throw new Error("Failed to load invoices.");

        const data = await res.json();
        const invoices = Array.isArray(data) ? data : (data.results || []);

        loading.hidden = true;
        content.hidden = false;

        if (invoices.length === 0) {
            emptyMsg.hidden = false;
            return;
        }

        const STATUS = {
            PAID:      { bg: '#d1fae5', color: '#065f46' },
            UNPAID:    { bg: '#fef3c7', color: '#92400e' },
            CANCELLED: { bg: '#f3f4f6', color: '#6b7280' }
        };

        invoices.forEach(inv => {
            const style = STATUS[inv.status] || STATUS.UNPAID;
            const card = document.createElement('div');
            card.style.cssText = 'background:#fff;border:1px solid var(--gray-200);border-radius:12px;padding:1.25rem;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:1rem';
            card.innerHTML = `
                <div>
                    <div style="font-weight:600;margin-bottom:.25rem">Invoice #${inv.invoice_number || inv.id}</div>
                    <div style="font-size:.875rem;color:var(--gray-600)">Issue date: ${inv.issue_date || '—'} &nbsp;·&nbsp; Booking #${inv.booking?.id || inv.booking}</div>
                </div>
                <div style="display:flex;align-items:center;gap:.75rem">
                    <strong style="font-size:1.1rem">$${inv.amount}</strong>
                    <span style="background:${style.bg};color:${style.color};padding:.2rem .6rem;border-radius:999px;font-size:.75rem;font-weight:600">${inv.status}</span>
                </div>
            `;
            list.appendChild(card);
        });

    } catch (err) {
        loading.hidden = true;
        errorState.hidden = false;
        errorState.textContent = err.message || "Failed to load invoices.";
    }
});
