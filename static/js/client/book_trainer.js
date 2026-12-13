/**
 * book_trainer.js
 * Booking flow for clients:
 *   1. Load trainer services  → service dropdown
 *   2. Select service + date  → fetch available slots
 *   3. Select slot            → show price summary
 *   4. Confirm                → POST /api/v1/bookings/ → redirect to checkout
 *
 * TRAINER_ID is injected by the template as a global const.
 * The booking API only needs: service, booking_date, start_time, notes
 * (trainer, end_time, price are all derived server-side from the service)
 */

let selectedService = null;
let selectedSlot    = null;

// ── Auth / fetch helpers ──────────────────────────────────────────────────────
function getToken() {
    return localStorage.getItem('access_token') || sessionStorage.getItem('access_token');
}

function getRefreshToken() {
    return localStorage.getItem('refresh_token') || sessionStorage.getItem('refresh_token');
}

async function apiFetch(url, opts = {}) {
    let token = getToken();
    if (!token) {
        window.location.replace('/client/login/');
        return null;
    }

    const headers = {
        'Content-Type': 'application/json',
        ...(opts.headers || {}),
        'Authorization': `Bearer ${token}`,
    };

    let res = await fetch(url, { ...opts, headers });

    // Token expired → try refresh once
    if (res.status === 401) {
        const refresh = getRefreshToken();
        if (refresh) {
            const rr = await fetch('/api/v1/auth/token/refresh/', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ refresh }),
            });
            if (rr.ok) {
                const data = await rr.json();
                token = data.access;
                localStorage.setItem('access_token', token);
                headers['Authorization'] = `Bearer ${token}`;
                res = await fetch(url, { ...opts, headers });
            } else {
                window.location.replace('/client/login/');
                return null;
            }
        } else {
            window.location.replace('/client/login/');
            return null;
        }
    }

    return res;
}

// ── UI helpers ────────────────────────────────────────────────────────────────
function showError(el, msg) {
    el.textContent = msg;
    el.style.display = 'block';
}

function clearError(el) {
    el.textContent = '';
    el.style.display = 'none';
}

function setSlotSelected(allBtns, activeBtn) {
    allBtns.forEach(b => {
        b.style.background = '#fff';
        b.style.color = '#000';
        b.style.borderColor = 'var(--gray-200)';
    });
    if (activeBtn) {
        activeBtn.style.background = 'var(--gray-900, #111)';
        activeBtn.style.color = '#fff';
        activeBtn.style.borderColor = 'var(--gray-900, #111)';
    }
}

function checkReady() {
    const ready = selectedService && dateInput.value && selectedSlot;
    bookBtn.disabled = !ready;
    bookBtn.style.opacity = ready ? '1' : '0.5';
    bookBtn.style.cursor  = ready ? 'pointer' : 'not-allowed';

    if (ready) {
        priceSummary.hidden = false;
        priceSummary.innerHTML = `
            <div style="display:flex;flex-direction:column;gap:.4rem">
                <div><strong>Service:</strong> ${selectedService.name}</div>
                <div><strong>Date:</strong> ${dateInput.value}</div>
                <div><strong>Time:</strong> ${selectedSlot.start} – ${selectedSlot.end}</div>
                <div><strong>Duration:</strong> ${selectedService.duration} min</div>
                <div><strong>Price:</strong> <strong style="color:#111">$${selectedService.price}</strong></div>
            </div>`;
    } else {
        priceSummary.hidden = true;
    }
}

// ── DOM refs (set after DOMContentLoaded) ─────────────────────────────────────
let loading, errorState, bookingForm, trainerNameEl,
    serviceSelect, serviceInfo, dateInput, slotsSection,
    slotsGrid, notesInput, priceSummary, bookBtn, bookError;

document.addEventListener('DOMContentLoaded', async () => {
    loading      = document.getElementById('loading-state');
    errorState   = document.getElementById('error-state');
    bookingForm  = document.getElementById('booking-form');
    trainerNameEl = document.getElementById('trainer-name');
    serviceSelect = document.getElementById('service-select');
    serviceInfo   = document.getElementById('service-info');
    dateInput     = document.getElementById('date-input');
    slotsSection  = document.getElementById('slots-section');
    slotsGrid     = document.getElementById('slots-grid');
    notesInput    = document.getElementById('notes-input');
    priceSummary  = document.getElementById('price-summary');
    bookBtn       = document.getElementById('book-btn');
    bookError     = document.getElementById('book-error');

    // ── Validate trainer ID ───────────────────────────────────────────────────
    // TRAINER_ID is set in template: path is /clients/book/<id>/
    // Use the global or extract from URL as fallback
    const tid = (typeof TRAINER_ID !== 'undefined' && TRAINER_ID)
        ? String(TRAINER_ID)
        : window.location.pathname.split('/').filter(Boolean).at(-2);

    if (!tid || tid === 'book') {
        loading.hidden = true;
        errorState.hidden = false;
        errorState.textContent = 'Invalid booking page URL.';
        return;
    }

    // ── Load trainer data ─────────────────────────────────────────────────────
    const res = await apiFetch(`/api/v1/trainers/discover/${tid}/`);
    if (!res) return;

    loading.hidden = true;

    if (res.status === 404) {
        errorState.hidden = false;
        errorState.textContent = 'Trainer not found.';
        return;
    }

    if (!res.ok) {
        errorState.hidden = false;
        errorState.textContent = 'Could not load trainer information.';
        return;
    }

    const trainer = await res.json();
    bookingForm.hidden = false;

    if (trainerNameEl) {
        trainerNameEl.textContent = `Book with ${trainer.name || trainer.email || 'Trainer'}`;
    }

    // ── Populate services ─────────────────────────────────────────────────────
    const activeServices = (trainer.services || []).filter(s => s.is_active);
    if (activeServices.length === 0) {
        serviceSelect.innerHTML = '<option value="">No services available</option>';
        serviceSelect.disabled = true;
    } else {
        activeServices.forEach(s => {
            const opt = document.createElement('option');
            opt.value = s.id;
            opt.textContent = `${s.name} — $${s.price} (${s.duration_minutes} min)`;
            opt.dataset.price    = s.price;
            opt.dataset.duration = s.duration_minutes;
            opt.dataset.name     = s.name;
            serviceSelect.appendChild(opt);
        });
    }

    // ── Date picker: min = today ──────────────────────────────────────────────
    dateInput.min = new Date().toISOString().split('T')[0];

    // ── Service change ────────────────────────────────────────────────────────
    serviceSelect.addEventListener('change', () => {
        const opt = serviceSelect.options[serviceSelect.selectedIndex];
        if (opt && opt.value) {
            selectedService = {
                id:       opt.value,
                price:    opt.dataset.price,
                duration: opt.dataset.duration,
                name:     opt.dataset.name || opt.textContent,
            };
            serviceInfo.textContent = `$${opt.dataset.price} · ${opt.dataset.duration} min`;
        } else {
            selectedService = null;
            serviceInfo.textContent = '';
        }
        selectedSlot = null;
        slotsSection.hidden = true;
        slotsGrid.innerHTML = '';
        checkReady();
    });

    // ── Date change → load slots ──────────────────────────────────────────────
    dateInput.addEventListener('change', async () => {
        if (!selectedService || !dateInput.value) return;

        slotsSection.hidden = false;
        slotsGrid.innerHTML = '<span style="color:var(--gray-500);font-size:.875rem">Loading available slots…</span>';
        selectedSlot = null;
        checkReady();

        const slotRes = await apiFetch(
            `/api/v1/bookings/availability/?service_id=${selectedService.id}&date=${dateInput.value}`
        );

        if (!slotRes || !slotRes.ok) {
            slotsGrid.innerHTML = '<span style="color:#ef4444;font-size:.875rem">Could not load slots. Please try again.</span>';
            return;
        }

        const data = await slotRes.json();

        // API returns either { slots: [...] } or { available_slots: [...] } or an array
        const slots = Array.isArray(data)
            ? data
            : (data.slots || data.available_slots || []);

        if (slots.length === 0) {
            slotsGrid.innerHTML = '<span style="color:var(--gray-500);font-size:.875rem">No available slots for this date.</span>';
            return;
        }

        slotsGrid.innerHTML = '';
        const slotBtns = [];
        slots.forEach(slot => {
            const btn = document.createElement('button');
            btn.type = 'button';
            btn.textContent = `${slot.start_time} – ${slot.end_time}`;
            btn.style.cssText = `
                padding: .5rem 1rem;
                border: 1px solid var(--gray-200);
                border-radius: 8px;
                cursor: pointer;
                background: #fff;
                font-family: inherit;
                font-size: .875rem;
                transition: all .15s;
            `;
            btn.addEventListener('click', () => {
                setSlotSelected(slotBtns, btn);
                selectedSlot = { start: slot.start_time, end: slot.end_time };
                checkReady();
            });
            slotBtns.push(btn);
            slotsGrid.appendChild(btn);
        });
    });

    // ── Confirm Booking ───────────────────────────────────────────────────────
    bookBtn.addEventListener('click', async () => {
        if (!selectedService || !selectedSlot || !dateInput.value) return;

        clearError(bookError);
        bookBtn.disabled = true;
        bookBtn.textContent = 'Booking…';

        // Only send the fields the serializer actually accepts as writable
        const payload = {
            service:      parseInt(selectedService.id, 10),
            booking_date: dateInput.value,
            start_time:   selectedSlot.start,
            notes:        notesInput ? notesInput.value.trim() : '',
        };

        const r = await apiFetch('/api/v1/bookings/', {
            method: 'POST',
            body:   JSON.stringify(payload),
        });

        bookBtn.textContent = 'Confirm Booking';

        if (r && r.ok) {
            const booking = await r.json();
            window.location.replace(`/clients/checkout/${booking.id}/`);
        } else {
            bookBtn.disabled = false;
            let errMsg = 'Could not create booking. Please try again.';
            if (r) {
                try {
                    const errData = await r.json();
                    // Flatten DRF error object into a readable string
                    const messages = Object.entries(errData)
                        .map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(', ') : v}`)
                        .join(' | ');
                    if (messages) errMsg = messages;
                } catch (_) {}
            }
            showError(bookError, errMsg);
        }
    });
});
