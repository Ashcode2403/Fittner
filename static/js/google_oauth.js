/**
 * static/js/google_oauth.js
 *
 * Django Allauth Google OAuth Integration.
 * Initiates the standard OAuth 2.0 authorization-code flow via Allauth.
 * Google Identity Services (GIS / gsi / google.accounts.id) has been completely removed.
 */
document.addEventListener('DOMContentLoaded', () => {
    const button = document.getElementById('google-login');
    if (!button) return;

    const role = (button.dataset.role || 'CLIENT').toUpperCase();
    const targetUrl = `/accounts/google/login/fittner/?role=${encodeURIComponent(role)}`;

    if (button.tagName.toLowerCase() !== 'a') {
        button.addEventListener('click', (e) => {
            e.preventDefault();
            window.location.href = targetUrl;
        });
    }
});
