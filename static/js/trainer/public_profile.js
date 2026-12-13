import { trainerApiFetch } from '/static/js/api.js';

document.addEventListener('DOMContentLoaded', async () => {
    const loading = document.getElementById('loading-state');
    const errorState = document.getElementById('error-state');
    const content = document.getElementById('public-profile-content');

    try {
        const [profRes, meRes, eduRes, specRes] = await Promise.all([
            trainerApiFetch('/api/v1/trainers/profile/'),
            trainerApiFetch('/api/v1/auth/me/'),
            trainerApiFetch('/api/v1/trainers/education/'),
            trainerApiFetch('/api/v1/trainers/specializations/')
        ]);

        if (!profRes || !profRes.ok) throw new Error("Could not load trainer profile.");

        const profile = await profRes.json();
        const user = meRes && meRes.ok ? await meRes.json() : {};

        loading.hidden = true;
        content.hidden = false;

        const photo = document.getElementById('trainer-photo');
        photo.src = profile.profile_photo || 'https://images.unsplash.com/photo-1534438327276-14e5300c3a48?w=150&h=150&fit=crop';

        const displayName = [user.first_name, user.last_name].filter(Boolean).join(" ") || user.username || user.email || "Trainer";
        document.getElementById('trainer-name').textContent = displayName;
        document.getElementById('trainer-location').textContent = '📍 ' + (profile.location || 'Remote');
        document.getElementById('trainer-exp').textContent = profile.years_of_experience || '0';
        document.getElementById('trainer-fee').textContent = profile.consultation_fee ? `$${profile.consultation_fee}` : '$0.00';
        document.getElementById('trainer-bio').textContent = profile.bio || 'No bio provided yet.';

        if (profile.is_verified) {
            document.getElementById('verified-badge').hidden = false;
        }

        if (specRes && specRes.ok) {
            const specData = await specRes.json();
            const specs = Array.isArray(specData) ? specData : (specData.results || []);
            const specList = document.getElementById('spec-list');
            if (specs.length > 0) {
                specList.innerHTML = specs.map(s => `<li style="margin-bottom:.4rem"><strong>${s.name}</strong> ${s.description ? `— ${s.description}` : ''}</li>`).join('');
            }
        }

        if (eduRes && eduRes.ok) {
            const eduData = await eduRes.json();
            const edus = Array.isArray(eduData) ? eduData : (eduData.results || []);
            const eduList = document.getElementById('edu-list');
            if (edus.length > 0) {
                eduList.innerHTML = edus.map(e => `
                    <div style="margin-bottom:.75rem">
                        <div style="font-weight:600">${e.qualification}</div>
                        <div style="color:var(--gray-600)">${e.institution} (${e.start_year || ''} - ${e.end_year || 'Present'})</div>
                    </div>
                `).join('');
            }
        }

    } catch (err) {
        loading.hidden = true;
        errorState.hidden = false;
        errorState.textContent = err.message || "Failed to load public profile.";
    }
});
