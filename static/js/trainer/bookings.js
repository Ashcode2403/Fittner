import { trainerApiFetch } from '/static/js/api.js';

let allBookings = [];
let currentFilter = 'ALL';

const STATUS_BADGE = {
    PENDING:   'background:#fef3c7;color:#92400e',
    CONFIRMED: 'background:#dbeafe;color:#1e40af',
    COMPLETED: 'background:#d1fae5;color:#065f46',
    CANCELLED: 'background:#f3f4f6;color:#6b7280',
};

function renderBookings() {
    const list = document.getElementById('trainer-bookings-list');
    const empty = document.getElementById('trainer-bookings-empty');

    const filtered = currentFilter === 'ALL' ? allBookings : allBookings.filter(b => b.status === currentFilter);

    if (filtered.length === 0) {
        list.innerHTML = '';
        empty.hidden = false;
        return;
    }

    empty.hidden = true;
    list.innerHTML = filtered.map(b => {
        const badge = STATUS_BADGE[b.status] || STATUS_BADGE.CANCELLED;
        const clientEmail = b.client?.email || `Client #${b.client?.id || b.client || 'N/A'}`;
        const serviceName = b.service?.name || 'Training Session';

        let actionButtons = '';
        if (b.status === 'PENDING') {
            actionButtons = `
                <button data-confirm="${b.id}" style="background:#16a34a;color:#fff;border:none;padding:.4rem .9rem;border-radius:6px;cursor:pointer;font-size:.8rem;font-weight:600">Accept</button>
                <button data-cancel="${b.id}" style="background:#fee2e2;color:#b91c1c;border:none;padding:.4rem .9rem;border-radius:6px;cursor:pointer;font-size:.8rem;font-weight:600">Decline</button>
            `;
        } else if (b.status === 'CONFIRMED') {
            actionButtons = `
                <button data-complete="${b.id}" style="background:var(--gray-900);color:#fff;border:none;padding:.4rem .9rem;border-radius:6px;cursor:pointer;font-size:.8rem;font-weight:600">Mark Completed</button>
                <button data-cancel="${b.id}" style="background:#fee2e2;color:#b91c1c;border:none;padding:.4rem .9rem;border-radius:6px;cursor:pointer;font-size:.8rem;font-weight:600">Cancel</button>
            `;
        }

        return `
            <div style="background:#fff;border:1px solid var(--gray-200);border-radius:12px;padding:1.25rem;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:1rem">
                <div>
                    <div style="font-weight:600;font-size:1.05rem;margin-bottom:.3rem">${serviceName}</div>
                    <div style="font-size:.875rem;color:var(--gray-600)">Client: <strong>${clientEmail}</strong></div>
                    <div style="font-size:.875rem;color:var(--gray-600);margin-top:.25rem">📅 ${b.booking_date} &nbsp;·&nbsp; ⏰ ${b.start_time} – ${b.end_time} &nbsp;·&nbsp; 💰 $${b.price}</div>
                    ${b.notes ? `<div style="font-size:.8rem;color:var(--gray-500);margin-top:.35rem;font-style:italic">"${b.notes}"</div>` : ''}
                </div>
                <div style="display:flex;align-items:center;gap:.6rem;flex-wrap:wrap">
                    <span style="${badge};padding:.25rem .75rem;border-radius:999px;font-size:.75rem;font-weight:600">${b.status}</span>
                    <a href="/trainer/bookings/${b.id}/" style="border:1px solid var(--gray-200);background:#fff;color:var(--gray-800);padding:.4rem .8rem;border-radius:6px;text-decoration:none;font-size:.8rem;font-weight:500">Details</a>
                    ${actionButtons}
                </div>
            </div>
        `;
    }).join('');

    // Bind Accept / Confirm
    list.querySelectorAll('[data-confirm]').forEach(btn => {
        btn.addEventListener('click', async () => {
            const id = btn.dataset.confirm;
            const res = await trainerApiFetch(`/api/v1/bookings/trainer/${id}/`, {
                method: 'PUT',
                body: JSON.stringify({ status: 'CONFIRMED' })
            });
            if (res && res.ok) {
                const b = allBookings.find(item => item.id == id);
                if (b) b.status = 'CONFIRMED';
                renderBookings();
            } else {
                alert('Could not accept booking.');
            }
        });
    });

    // Bind Complete
    list.querySelectorAll('[data-complete]').forEach(btn => {
        btn.addEventListener('click', async () => {
            const id = btn.dataset.complete;
            const res = await trainerApiFetch(`/api/v1/bookings/trainer/${id}/`, {
                method: 'PUT',
                body: JSON.stringify({ status: 'COMPLETED' })
            });
            if (res && res.ok) {
                const b = allBookings.find(item => item.id == id);
                if (b) b.status = 'COMPLETED';
                renderBookings();
            } else {
                alert('Could not complete booking.');
            }
        });
    });

    // Bind Cancel / Decline
    list.querySelectorAll('[data-cancel]').forEach(btn => {
        btn.addEventListener('click', async () => {
            const id = btn.dataset.cancel;
            const reason = prompt('Reason for cancelling / declining (optional):') ?? '';
            const res = await trainerApiFetch(`/api/v1/bookings/${id}/cancel/`, {
                method: 'POST',
                body: JSON.stringify({ cancellation_reason: reason })
            });
            if (res && res.ok) {
                const b = allBookings.find(item => item.id == id);
                if (b) b.status = 'CANCELLED';
                renderBookings();
            } else {
                alert('Could not cancel booking.');
            }
        });
    });
}

document.addEventListener('DOMContentLoaded', async () => {
    const loading = document.getElementById('loading-state');
    const errorState = document.getElementById('error-state');
    const content = document.getElementById('bookings-content');

    // Tabs
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('.tab-btn').forEach(b => {
                b.style.background = '#fff';
                b.style.color = 'var(--gray-700)';
            });
            btn.style.background = 'var(--gray-900)';
            btn.style.color = '#fff';
            currentFilter = btn.dataset.status;
            renderBookings();
        });
    });

    try {
        const res = await trainerApiFetch('/api/v1/bookings/trainer/');
        if (!res) return;
        if (!res.ok) throw new Error("Could not load bookings.");

        const data = await res.json();
        allBookings = Array.isArray(data) ? data : (data.results || []);

        loading.hidden = true;
        content.hidden = false;
        renderBookings();

    } catch (err) {
        loading.hidden = true;
        errorState.hidden = false;
        errorState.textContent = err.message || "Failed to load bookings.";
    }
});
