import { apiFetch } from '/static/js/api.js';

const STATUS_BADGE = {
    PENDING:   'background:#fef3c7;color:#92400e;padding:.2rem .6rem;border-radius:999px;font-size:.75rem;font-weight:600',
    CONFIRMED: 'background:#dbeafe;color:#1e40af;padding:.2rem .6rem;border-radius:999px;font-size:.75rem;font-weight:600',
    COMPLETED: 'background:#d1fae5;color:#065f46;padding:.2rem .6rem;border-radius:999px;font-size:.75rem;font-weight:600',
    CANCELLED: 'background:#f3f4f6;color:#6b7280;padding:.2rem .6rem;border-radius:999px;font-size:.75rem;font-weight:600',
};

let allBookings = [];
let currentStatus = 'ALL';

function renderBookings() {
    const list = document.getElementById('bookings-list');
    const filtered = currentStatus === 'ALL' ? allBookings : allBookings.filter(b => b.status === currentStatus);
    if (filtered.length === 0) {
        list.innerHTML = '<p style="text-align:center;color:var(--gray-500);padding:2rem">No bookings found.</p>';
        return;
    }
    list.innerHTML = filtered.map(b => {
        const badge = STATUS_BADGE[b.status] || STATUS_BADGE.CANCELLED;
        const trainerName = b.trainer_name || b.trainer?.name || b.trainer?.email || `Trainer #${b.trainer || b.trainer?.id || ''}`;
        const svcName = b.service_name || b.service?.name || `Service #${b.service || b.service?.id || ''}`;
        const canCancel = b.status === 'PENDING' || b.status === 'CONFIRMED';
        return `
        <div class="card" style="background:#fff;border:1px solid var(--gray-200);border-radius:12px;padding:1.25rem;margin-bottom:1rem;display:flex;justify-content:space-between;align-items:center;gap:1rem;flex-wrap:wrap">
            <div>
                <div style="font-weight:600;margin-bottom:.25rem">${svcName} with ${trainerName}</div>
                <div style="font-size:.875rem;color:var(--gray-600)">${b.booking_date} &nbsp;·&nbsp; ${b.start_time} – ${b.end_time}</div>
                <div style="font-size:.875rem;color:var(--gray-600);margin-top:.25rem">Price: $${b.price}</div>
            </div>
            <div style="display:flex;align-items:center;gap:.75rem;flex-shrink:0">
                <span style="${badge}">${b.status}</span>
                <a href="/clients/bookings/${b.id}/" style="background:var(--gray-900);color:#fff;padding:.5rem 1rem;border-radius:8px;text-decoration:none;font-size:.875rem;font-weight:500">Details</a>
                ${canCancel ? `<button data-cancel="${b.id}" style="background:#fee2e2;color:#b91c1c;border:none;padding:.5rem 1rem;border-radius:8px;cursor:pointer;font-size:.875rem;font-weight:500">Cancel</button>` : ''}
            </div>
        </div>`;
    }).join('');

    list.querySelectorAll('[data-cancel]').forEach(btn => {
        btn.addEventListener('click', () => cancelBooking(btn.dataset.cancel));
    });
}

async function cancelBooking(id) {
    const reason = prompt('Cancellation reason (optional):') ?? '';
    const res = await apiFetch(`/api/v1/bookings/${id}/cancel/`, {
        method: 'POST',
        body: JSON.stringify({ cancellation_reason: reason }),
    });
    if (res && res.ok) {
        const booking = allBookings.find(b => b.id == id);
        if (booking) booking.status = 'CANCELLED';
        renderBookings();
    } else {
        alert('Could not cancel booking. Please try again.');
    }
}

document.addEventListener('DOMContentLoaded', async () => {
    const loading = document.getElementById('loading-state');
    const errorState = document.getElementById('error-state');
    const content = document.getElementById('bookings-content');

    const res = await apiFetch('/api/v1/bookings/');
    if (!res) return;
    if (!res.ok) {
        loading.hidden = true;
        errorState.hidden = false;
        errorState.textContent = 'Failed to load bookings.';
        return;
    }

    const data = await res.json();
    allBookings = Array.isArray(data) ? data : (data.results || []);

    loading.hidden = true;
    content.hidden = false;
    renderBookings();

    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            currentStatus = btn.dataset.status;
            renderBookings();
        });
    });
});
