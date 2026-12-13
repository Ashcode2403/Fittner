import { trainerApiFetch } from '/static/js/api.js';

const DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
let slots = [];

function renderWeekly() {
    const container = document.getElementById('days-container');
    container.innerHTML = '';

    DAYS.forEach((dayName, dayIndex) => {
        const daySlots = slots.filter(s => s.day_of_week === dayIndex);
        const dayCard = document.createElement('div');
        dayCard.style.cssText = 'background:#fff;border:1px solid var(--gray-200);border-radius:12px;padding:1.25rem;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:1rem';

        let slotsHtml = '';
        if (daySlots.length === 0) {
            slotsHtml = '<span style="color:var(--gray-400);font-size:.875rem">No working hours set</span>';
        } else {
            slotsHtml = daySlots.map(s => `
                <div style="display:inline-flex;align-items:center;gap:.5rem;background:var(--gray-50,#f9fafb);border:1px solid var(--gray-200);padding:.35rem .75rem;border-radius:6px;font-size:.875rem">
                    <span>⏰ ${s.start_time.slice(0,5)} – ${s.end_time.slice(0,5)}</span>
                    <button data-delete-slot="${s.id}" style="background:none;border:none;color:#ef4444;cursor:pointer;font-weight:700;padding:0 .2rem" title="Remove slot">&times;</button>
                </div>
            `).join(' ');
        }

        dayCard.innerHTML = `
            <div style="font-weight:600;min-width:110px">${dayName}</div>
            <div style="flex:1;display:flex;gap:.5rem;flex-wrap:wrap;align-items:center">${slotsHtml}</div>
        `;

        container.appendChild(dayCard);
    });

    // Bind delete buttons
    container.querySelectorAll('[data-delete-slot]').forEach(btn => {
        btn.addEventListener('click', async () => {
            const id = btn.dataset.deleteSlot;
            const res = await trainerApiFetch(`/api/v1/trainers/availability/${id}/`, { method: 'DELETE' });
            if (res && (res.ok || res.status === 204)) {
                slots = slots.filter(s => s.id != id);
                renderWeekly();
            } else {
                alert('Failed to remove time slot.');
            }
        });
    });
}

document.addEventListener('DOMContentLoaded', async () => {
    const loading = document.getElementById('loading-state');
    const errorState = document.getElementById('error-state');
    const content = document.getElementById('avail-content');
    const form = document.getElementById('availForm');

    try {
        const res = await trainerApiFetch('/api/v1/trainers/availability/');
        if (!res) return;
        if (!res.ok) throw new Error("Could not load availability schedule.");

        const data = await res.json();
        slots = Array.isArray(data) ? data : (data.results || []);

        loading.hidden = true;
        content.hidden = false;
        renderWeekly();

    } catch (err) {
        loading.hidden = true;
        errorState.hidden = false;
        errorState.textContent = err.message || "Failed to load availability.";
    }

    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const day_of_week = parseInt(document.getElementById('slot-day').value);
        const start_time = document.getElementById('slot-start').value;
        const end_time = document.getElementById('slot-end').value;

        if (start_time >= end_time) {
            alert('End time must be after start time.');
            return;
        }

        const btn = document.getElementById('btn-add-slot');
        btn.disabled = true;

        try {
            const res = await trainerApiFetch('/api/v1/trainers/availability/', {
                method: 'POST',
                body: JSON.stringify({
                    day_of_week,
                    start_time,
                    end_time,
                    is_available: true
                })
            });

            if (!res || !res.ok) {
                const errData = res ? await res.json().catch(() => ({})) : {};
                throw new Error(Object.values(errData).flat().join(" ") || "Failed to save slot.");
            }

            const created = await res.json();
            slots.push(created);
            renderWeekly();
            document.getElementById('slot-start').value = '';
            document.getElementById('slot-end').value = '';

        } catch (err) {
            alert(err.message || "Could not add time slot.");
        } finally {
            btn.disabled = false;
        }
    });
});
