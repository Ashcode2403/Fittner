import { apiFetch } from '/static/js/api.js';

document.addEventListener('DOMContentLoaded', async () => {
    const grid = document.getElementById('trainer-grid');
    const loading = document.getElementById('loading-state');
    const errorState = document.getElementById('error-state');

    // ── Active nav highlight ──────────────────────────────────────────
    const currentPath = window.location.pathname;
    document.querySelectorAll('.sidebar-nav .nav-item').forEach(link => {
        link.classList.remove('active');
        link.removeAttribute('aria-current');
        if (link.getAttribute('href') === currentPath) {
            link.classList.add('active');
            link.setAttribute('aria-current', 'page');
        }
    });

    function showError(message) {
        hideLoading();
        if (errorState) {
            errorState.hidden = false;
            errorState.textContent = message;
        } else if (grid) {
            grid.textContent = message;
        }
    }

    function hideLoading() {
        if (!loading) return;
        loading.hidden = true;
        loading.style.display = 'none';
    }

    const controller = new AbortController();
    const timeoutId = window.setTimeout(() => controller.abort(), 15000);
    try {
        // Trainer Discovery List: GET /api/v1/trainers/
        const response = await apiFetch('/api/v1/trainers/', {
            signal: controller.signal,
        });

        if (!response) return;

        if (!response.ok) throw new Error('Failed to load trainers.');

        const data = await response.json();

        hideLoading();

        // Handle both paginated (results) and plain list responses
        const trainers = Array.isArray(data) ? data : (data.results || []);

        if (trainers.length === 0) {
            grid.innerHTML = '<p style="grid-column:1/-1;text-align:center;color:var(--gray-500)">No trainers found yet.</p>';
            return;
        }

        trainers.forEach(trainer => {
            const card = document.createElement('div');
            card.className = 'trainer-card';

            const avatarUrl = trainer.profile_photo
                || 'https://images.unsplash.com/photo-1517836357463-d25dfeac3438?w=150&h=150&fit=crop';
            const name = trainer.name || trainer.email || 'Trainer';
            const location = trainer.location || 'Remote';
            const experience = trainer.years_of_experience || 0;
            const fee = trainer.consultation_fee ? `$${trainer.consultation_fee}` : 'Free';
            const verified = trainer.is_verified
                ? '<span style="color:#22c55e;font-size:.75rem;">✔ Verified</span>'
                : '';
            const specs = (trainer.specializations || []).slice(0, 3).join(' · ') || 'General Fitness';

            card.innerHTML = `
                <div class="trainer-header">
                    <img src="${avatarUrl}" alt="${name}" class="trainer-avatar" onerror="this.src='https://images.unsplash.com/photo-1517836357463-d25dfeac3438?w=64&h=64&fit=crop'">
                    <div class="trainer-info">
                        <h3>${name} ${verified}</h3>
                        <p>📍 ${location}</p>
                    </div>
                </div>
                <p style="font-size:.875rem;color:var(--gray-600);margin:0">${specs}</p>
                <div class="trainer-stats">
                    <span>💼 ${experience} yrs exp</span>
                    <span>💰 ${fee}</span>
                </div>
                <a href="/clients/trainers/${trainer.id}/" class="btn-view">View Profile</a>
            `;
            grid.appendChild(card);
        });

    } catch (error) {
        showError(
            error.name === 'AbortError'
                ? 'Loading trainers timed out. Please try again.'
                : (error.message || 'Unable to load trainers. Please try again.')
        );
    } finally {
        window.clearTimeout(timeoutId);
        hideLoading();
    }
});
