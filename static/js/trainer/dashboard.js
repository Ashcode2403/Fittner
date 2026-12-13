import { trainerApiFetch } from '/static/js/api.js';

document.addEventListener('DOMContentLoaded', async () => {
    const loading = document.getElementById('loading-state');
    const errorState = document.getElementById('error-state');
    const content = document.getElementById('dashboard-content');
    const greeting = document.getElementById('trainer-greeting-name');

    try {
        const [meRes, bookingsRes, profileRes, membershipsRes] = await Promise.all([
            trainerApiFetch('/api/v1/auth/me/'),
            trainerApiFetch('/api/v1/bookings/trainer/'),
            trainerApiFetch('/api/v1/trainers/profile/'),
            trainerApiFetch('/api/v1/memberships/'),
        ]);

        if (!meRes || !bookingsRes) return;

        if (meRes.ok) {
            const user = await meRes.json();
            const displayName = [user.first_name, user.last_name].filter(Boolean).join(" ") || user.username || user.email?.split("@")[0] || "Coach";
            if (greeting) greeting.textContent = displayName;
        }

        if (profileRes?.ok) {
            const profile = await profileRes.json();
            const isIncomplete = !profile.bio?.trim() || !profile.location?.trim();
            const completionLink = document.getElementById('complete-trainer-profile-link');
            if (completionLink && isIncomplete) {
                completionLink.hidden = false;
                completionLink.style.display = 'inline-flex';
            }
        }

        if (membershipsRes?.ok) {
            const membershipsData = await membershipsRes.json();
            const memberships = Array.isArray(membershipsData)
                ? membershipsData
                : (membershipsData.results || []);
            const hasCurrentMembership = memberships.some(membership => membership.is_current);

            if (!hasCurrentMembership) {
                document.getElementById('membership-expired-alert').hidden = false;
            }
        }

        if (!bookingsRes.ok) throw new Error("Failed to load trainer bookings.");

        const bookingsData = await bookingsRes.json();
        const bookings = Array.isArray(bookingsData) ? bookingsData : (bookingsData.results || []);

        loading.hidden = true;
        content.hidden = false;

        let pendingCount = 0;
        let confirmedCount = 0;
        let completedCount = 0;

        bookings.forEach(b => {
            if (b.status === 'PENDING') pendingCount++;
            else if (b.status === 'CONFIRMED') confirmedCount++;
            else if (b.status === 'COMPLETED') completedCount++;
        });

        document.getElementById('stat-pending').textContent = pendingCount;
        document.getElementById('stat-confirmed').textContent = confirmedCount;
        document.getElementById('stat-completed').textContent = completedCount;
        document.getElementById('stat-total').textContent = bookings.length;

        const previewList = document.getElementById('bookings-preview-list');
        const emptyMsg = document.getElementById('bookings-empty-msg');

        if (bookings.length === 0) {
            emptyMsg.hidden = false;
        } else {
            const recent = bookings.slice(0, 5);
            const STATUS_BADGE = {
                PENDING:   'background:#fef3c7;color:#92400e',
                CONFIRMED: 'background:#dbeafe;color:#1e40af',
                COMPLETED: 'background:#d1fae5;color:#065f46',
                CANCELLED: 'background:#f3f4f6;color:#6b7280',
            };

            previewList.innerHTML = recent.map(b => {
                const clientName = b.client?.email || `Client #${b.client?.id || b.client || 'N/A'}`;
                const svcName = b.service?.name || 'Session';
                const badge = STATUS_BADGE[b.status] || STATUS_BADGE.CANCELLED;

                return `
                    <div style="border-top:1px solid var(--gray-100);padding:1rem 0;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:.75rem">
                        <div>
                            <div style="font-weight:600;margin-bottom:.2rem">${svcName} with ${clientName}</div>
                            <div style="font-size:.875rem;color:var(--gray-600)">📅 ${b.booking_date} · ⏰ ${b.start_time} – ${b.end_time}</div>
                        </div>
                        <div style="display:flex;align-items:center;gap:1rem">
                            <span style="${badge};padding:.2rem .6rem;border-radius:999px;font-size:.75rem;font-weight:600">${b.status}</span>
                            <a href="/trainer/bookings/${b.id}/" style="background:var(--gray-900);color:#fff;padding:.4rem .8rem;border-radius:6px;text-decoration:none;font-size:.8rem;font-weight:500">View</a>
                        </div>
                    </div>
                `;
            }).join('');
        }

    } catch (err) {
        loading.hidden = true;
        errorState.hidden = false;
        errorState.textContent = err.message || "Failed to load dashboard.";
    }
});
