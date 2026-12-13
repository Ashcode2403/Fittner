import { apiFetch } from '/static/js/api.js';

document.addEventListener('DOMContentLoaded', async () => {
    const loading = document.getElementById('loading-state');
    const errorState = document.getElementById('error-state');
    const content = document.getElementById('profile-content');
    const trainerId = window.trainerId;

    if (!loading || !errorState || !content) return;

    // Active nav highlight
    document.querySelectorAll('.sidebar-nav .nav-item').forEach(link => {
        link.classList.remove('active');
        link.removeAttribute('aria-current');
        if (link.id === 'nav-trainers') {
            link.classList.add('active');
            link.setAttribute('aria-current', 'page');
        }
    });

    function getToken() {
        return localStorage.getItem('access_token') || sessionStorage.getItem('access_token');
    }

    function showError(message) {
        loading.hidden = true;
        content.hidden = true;
        errorState.hidden = false;
        errorState.textContent = message;
    }

    try {
        const token = getToken();
        if (!token) {
            window.location.replace('/client/login/');
            return;
        }

        if (!trainerId) {
            throw new Error('Invalid trainer page.');
        }

        // GET /api/v1/trainers/discover/<id>/
        const response = await fetch(`/api/v1/trainers/discover/${trainerId}/`, {
            headers: { 'Authorization': `Bearer ${token}` }
        });

        if (response.status === 401) {
            window.location.replace('/client/login/');
            return;
        }

        if (response.status === 404) {
            showError('Trainer not found.');
            return;
        }

        if (!response.ok) throw new Error('Failed to load trainer details.');

        const trainer = await response.json();

        errorState.hidden = true;
        content.hidden = false;

        // ── Header ──────────────────────────────────────────────────
        const avatarUrl = trainer.profile_photo
            || 'https://images.unsplash.com/photo-1517836357463-d25dfeac3438?w=150&h=150&fit=crop';
        document.getElementById('trainer-photo').src = avatarUrl;
        document.getElementById('trainer-photo').alt = trainer.name;
        document.getElementById('trainer-name').textContent = trainer.name || trainer.email;
        document.getElementById('trainer-location').textContent = '📍 ' + (trainer.location || 'Remote');
        document.getElementById('trainer-fee').textContent = trainer.consultation_fee
            ? `Consultation Fee: $${trainer.consultation_fee}`
            : 'Free Consultation';

        // Wire up Book Session button
        const bookBtn = document.getElementById('btn-book-session');
        if (bookBtn) {
            bookBtn.href = `/clients/book/${trainerId}/`;
        }

        const messageBtn = document.getElementById('btn-message-trainer');
        const messageStatus = document.getElementById('message-trainer-status');
        const trainerUserId = trainer.user_id || trainer.user;
        if (messageBtn && trainerUserId) {
            messageBtn.addEventListener('click', async () => {
                messageBtn.disabled = true;
                messageBtn.textContent = 'Starting chat...';
                messageStatus.textContent = 'Connecting to trainer...';
                messageStatus.hidden = false;
                try {
                    const conversationResponse = await apiFetch('/api/v1/messaging/conversations/', {
                        method: 'POST',
                        body: JSON.stringify({ participant: trainerUserId }),
                    });

                    if (conversationResponse?.ok) {
                        const conversation = await conversationResponse.json();
                        window.location.href = `/clients/messages/${conversation.id}/`;
                        return;
                    }

                    const error = conversationResponse
                        ? await conversationResponse.json().catch(() => ({}))
                        : {};
                    messageStatus.textContent = Object.values(error).flat().join(' ')
                        || 'Unable to start a conversation with this trainer.';
                } catch {
                    messageStatus.textContent = 'Unable to connect. Please try again.';
                }
                messageStatus.hidden = false;
                messageBtn.disabled = false;
                messageBtn.textContent = 'Message trainer';
            });
        } else if (messageBtn) {
            messageBtn.hidden = true;
        }

        // ── Bio ──────────────────────────────────────────────────────
        document.getElementById('trainer-bio').textContent = trainer.bio || 'No bio provided.';

        // ── Specializations ──────────────────────────────────────────
        const specList = document.getElementById('trainer-specializations');
        specList.innerHTML = '';
        (trainer.specializations || []).forEach(s => {
            const li = document.createElement('li');
            li.textContent = s.name || s;
            specList.appendChild(li);
        });
        if (!trainer.specializations || trainer.specializations.length === 0) {
            specList.innerHTML = '<li>None listed</li>';
        }

        // ── Services ─────────────────────────────────────────────────
        const servicesDiv = document.getElementById('trainer-services');
        if (servicesDiv) {
            servicesDiv.innerHTML = '';
            (trainer.services || []).forEach(s => {
                const el = document.createElement('div');
                el.className = 'service-item';
                el.innerHTML = `
                    <strong>${s.name}</strong>
                    <span>$${s.price} · ${s.duration_minutes} min</span>
                    <p>${s.description || ''}</p>
                `;
                servicesDiv.appendChild(el);
            });
            if (!trainer.services || trainer.services.length === 0) {
                servicesDiv.innerHTML = '<p>No services listed.</p>';
            }
        }

        // ── Experience ────────────────────────────────────────────────
        const expDiv = document.getElementById('trainer-experience');
        expDiv.innerHTML = '';
        (trainer.experiences || []).forEach(e => {
            const el = document.createElement('div');
            el.style.marginBottom = '1rem';
            el.innerHTML = `
                <strong>${e.position}</strong> at ${e.organization}
                <br><small>${e.start_date} – ${e.is_current ? 'Present' : (e.end_date || '')}</small>
                <p style="margin:.25rem 0 0">${e.description || ''}</p>
            `;
            expDiv.appendChild(el);
        });
        if (!trainer.experiences || trainer.experiences.length === 0) {
            expDiv.innerHTML = `<p>${trainer.years_of_experience ? trainer.years_of_experience + ' years of professional experience.' : 'No experience listed.'}</p>`;
        }

        // ── Availability ──────────────────────────────────────────────
        const availDiv = document.getElementById('trainer-availability');
        if (availDiv) {
            const days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
            availDiv.innerHTML = '';
            (trainer.availabilities || []).filter(a => a.is_available).forEach(a => {
                const el = document.createElement('div');
                el.innerHTML = `<strong>${days[a.day_of_week]}</strong>: ${a.start_time} – ${a.end_time}`;
                availDiv.appendChild(el);
            });
            if (!trainer.availabilities || trainer.availabilities.length === 0) {
                availDiv.innerHTML = '<p>Availability not set.</p>';
            }
        }

    } catch (error) {
        showError(error.message || 'Unable to load trainer details.');
    } finally {
        loading.hidden = true;
    }
});
