import { trainerApiFetch } from '/static/js/api.js';

document.addEventListener('DOMContentLoaded', async () => {
    const loading = document.getElementById('loading-state');
    const errorState = document.getElementById('error-state');
    const content = document.getElementById('earnings-content');

    try {
        const res = await trainerApiFetch('/api/v1/bookings/trainer/');
        if (!res) return;
        if (!res.ok) throw new Error("Could not calculate earnings.");

        const data = await res.json();
        const bookings = Array.isArray(data) ? data : (data.results || []);

        loading.hidden = true;
        content.hidden = false;

        let totalGross = 0;
        let completedCount = 0;
        let pendingVal = 0;

        const completedBookings = [];

        bookings.forEach(b => {
            const price = parseFloat(b.price) || 0;
            if (b.status === 'COMPLETED') {
                totalGross += price;
                completedCount++;
                completedBookings.push(b);
            } else if (b.status === 'CONFIRMED' || b.status === 'PENDING') {
                pendingVal += price;
            }
        });

        document.getElementById('stat-total-gross').textContent = `$${totalGross.toFixed(2)}`;
        document.getElementById('stat-completed-sessions').textContent = completedCount;
        document.getElementById('stat-pending-val').textContent = `$${pendingVal.toFixed(2)}`;

        const list = document.getElementById('completed-bookings-list');
        const empty = document.getElementById('earnings-empty');

        if (completedBookings.length === 0) {
            empty.hidden = false;
        } else {
            empty.hidden = true;
            list.innerHTML = completedBookings.map(b => {
                const clientEmail = b.client?.email || `Client #${b.client?.id || b.client || 'N/A'}`;
                const svcName = b.service?.name || 'Session';
                return `
                    <div style="border-top:1px solid var(--gray-100);padding:1rem 0;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:.75rem">
                        <div>
                            <div style="font-weight:600">${svcName} — ${clientEmail}</div>
                            <div style="font-size:.875rem;color:var(--gray-600)">Completed on ${b.booking_date} (${b.start_time} - ${b.end_time})</div>
                        </div>
                        <div style="font-weight:700;font-size:1.1rem;color:#16a34a">+$${b.price}</div>
                    </div>
                `;
            }).join('');
        }

    } catch (err) {
        loading.hidden = true;
        errorState.hidden = false;
        errorState.textContent = err.message || "Failed to calculate earnings.";
    }
});
