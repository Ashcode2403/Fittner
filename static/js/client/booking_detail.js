import { apiFetch } from '/static/js/api.js';

document.addEventListener('DOMContentLoaded', async () => {
    const loading = document.getElementById('loading-state');
    const errorState = document.getElementById('error-state');
    const content = document.getElementById('booking-content');

    const res = await apiFetch(`/api/v1/bookings/${BOOKING_ID}/`);
    if (!res) return;
    if (!res.ok) {
        loading.hidden = true;
        errorState.hidden = false;
        errorState.textContent = 'Booking not found.';
        return;
    }

    const b = await res.json();
    loading.hidden = true;
    content.hidden = false;

    const STATUS_BADGE = {
        PENDING:   'background:#fef3c7;color:#92400e',
        CONFIRMED: 'background:#dbeafe;color:#1e40af',
        COMPLETED: 'background:#d1fae5;color:#065f46',
        CANCELLED: 'background:#f3f4f6;color:#6b7280',
    };

    const trainerName = b.trainer_name || b.trainer?.name || b.trainer?.email || `Trainer #${b.trainer || b.trainer?.id || ''}`;
    const svcName = b.service_name || b.service?.name || `Service #${b.service || b.service?.id || ''}`;
    document.getElementById('booking-title').textContent = `${svcName} with ${trainerName}`;

    const badge = STATUS_BADGE[b.status] || STATUS_BADGE.CANCELLED;
    document.getElementById('booking-info').innerHTML = `
        <table style="border-collapse:collapse;width:100%;font-size:.875rem">
            <tr><td style="padding:.5rem 0;color:var(--gray-500);width:160px">Status</td><td><span style="${badge};padding:.2rem .6rem;border-radius:999px;font-size:.75rem;font-weight:600">${b.status}</span></td></tr>
            <tr><td style="padding:.5rem 0;color:var(--gray-500)">Date</td><td>${b.booking_date}</td></tr>
            <tr><td style="padding:.5rem 0;color:var(--gray-500)">Time</td><td>${b.start_time} – ${b.end_time}</td></tr>
            <tr><td style="padding:.5rem 0;color:var(--gray-500)">Price</td><td>$${b.price}</td></tr>
            <tr><td style="padding:.5rem 0;color:var(--gray-500)">Service</td><td>${svcName}</td></tr>
            <tr><td style="padding:.5rem 0;color:var(--gray-500)">Trainer</td><td>${trainerName}</td></tr>
            ${b.notes ? `<tr><td style="padding:.5rem 0;color:var(--gray-500)">Notes</td><td>${b.notes}</td></tr>` : ''}
            ${b.cancellation_reason ? `<tr><td style="padding:.5rem 0;color:var(--gray-500)">Cancellation</td><td>${b.cancellation_reason}</td></tr>` : ''}
        </table>
    `;

    if (b.status === 'PENDING' || b.status === 'CONFIRMED') {
        const cancelSection = document.getElementById('cancel-section');
        cancelSection.hidden = false;
        document.getElementById('cancel-btn').addEventListener('click', async () => {
            const reason = document.getElementById('cancel-reason').value;
            const r = await apiFetch(`/api/v1/bookings/${BOOKING_ID}/cancel/`, {
                method: 'POST',
                body: JSON.stringify({ cancellation_reason: reason }),
            });
            if (r && r.ok) {
                window.location.reload();
            } else {
                alert('Could not cancel. Please try again.');
            }
        });
    }
});
