import { trainerApiFetch } from '/static/js/api.js';

const STATUS_BADGE = {
    PENDING:   { bg: '#fef3c7', color: '#92400e' },
    CONFIRMED: { bg: '#dbeafe', color: '#1e40af' },
    COMPLETED: { bg: '#d1fae5', color: '#065f46' },
    CANCELLED: { bg: '#f3f4f6', color: '#6b7280' },
};

document.addEventListener('DOMContentLoaded', async () => {
    const loading = document.getElementById('loading-state');
    const errorState = document.getElementById('error-state');
    const content = document.getElementById('booking-detail-content');

    try {
        const res = await trainerApiFetch(`/api/v1/bookings/trainer/${BOOKING_ID}/`);
        if (!res) return;
        if (!res.ok) throw new Error("Booking not found.");

        const b = await res.json();
        loading.hidden = true;
        content.hidden = false;

        document.getElementById('svc-name').textContent = b.service?.name || 'Training Session';
        document.getElementById('booking-price').textContent = `$${b.price}`;
        document.getElementById('client-email').textContent = b.client?.email || `Client #${b.client?.id || b.client || 'N/A'}`;
        document.getElementById('booking-date').textContent = b.booking_date;
        document.getElementById('booking-time').textContent = `${b.start_time} – ${b.end_time}`;
        document.getElementById('booking-notes').textContent = b.notes || 'None';

        if (b.cancellation_reason) {
            document.getElementById('cancel-reason-row').hidden = false;
            document.getElementById('booking-cancel-reason').textContent = b.cancellation_reason;
        }

        const badge = document.getElementById('booking-status-badge');
        badge.textContent = b.status;
        const style = STATUS_BADGE[b.status] || STATUS_BADGE.CANCELLED;
        badge.style.background = style.bg;
        badge.style.color = style.color;

        const btnConfirm = document.getElementById('btn-action-confirm');
        const btnComplete = document.getElementById('btn-action-complete');
        const btnCancel = document.getElementById('btn-action-cancel');

        if (b.status === 'PENDING') {
            btnConfirm.hidden = false;
            btnCancel.hidden = false;
        } else if (b.status === 'CONFIRMED') {
            btnComplete.hidden = false;
            btnCancel.hidden = false;
        }

        btnConfirm.addEventListener('click', async () => {
            const r = await trainerApiFetch(`/api/v1/bookings/trainer/${BOOKING_ID}/`, {
                method: 'PUT',
                body: JSON.stringify({ status: 'CONFIRMED' })
            });
            if (r && r.ok) window.location.reload();
            else alert('Could not accept booking.');
        });

        btnComplete.addEventListener('click', async () => {
            const r = await trainerApiFetch(`/api/v1/bookings/trainer/${BOOKING_ID}/`, {
                method: 'PUT',
                body: JSON.stringify({ status: 'COMPLETED' })
            });
            if (r && r.ok) window.location.reload();
            else alert('Could not mark completed.');
        });

        btnCancel.addEventListener('click', async () => {
            const reason = prompt('Cancellation reason:') ?? '';
            const r = await trainerApiFetch(`/api/v1/bookings/${BOOKING_ID}/cancel/`, {
                method: 'POST',
                body: JSON.stringify({ cancellation_reason: reason })
            });
            if (r && r.ok) window.location.reload();
            else alert('Could not cancel booking.');
        });

    } catch (err) {
        loading.hidden = true;
        errorState.hidden = false;
        errorState.textContent = err.message || "Failed to load booking details.";
    }
});
