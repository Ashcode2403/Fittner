import { gymApiFetch } from '/static/js/api.js';

let gymId = null;
let affiliatedTrainers = [];

function renderAffiliatedTrainers() {
    const list = document.getElementById('gym-trainers-list');
    const empty = document.getElementById('gym-trainers-empty');

    if (affiliatedTrainers.length === 0) {
        list.innerHTML = '';
        empty.hidden = false;
        return;
    }

    empty.hidden = true;
    list.innerHTML = affiliatedTrainers.map(item => {
        const t = item.trainer || {};
        const user = t.user || {};
        const name = [user.first_name, user.last_name].filter(Boolean).join(" ") || user.email || `Coach #${t.id}`;
        const joined = item.joined_at || 'Recently';

        return `
            <div style="background:#fff;border:1px solid var(--gray-200);border-radius:12px;padding:1.25rem;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:1rem">
                <div style="display:flex;align-items:center;gap:1rem">
                    <div style="width:48px;height:48px;border-radius:50%;background:var(--gray-200);display:flex;align-items:center;justify-content:center;font-weight:700">
                        ${name.charAt(0).toUpperCase()}
                    </div>
                    <div>
                        <div style="font-weight:600;font-size:1.05rem;margin-bottom:.2rem">${name}</div>
                        <div style="font-size:.875rem;color:var(--gray-600)">Joined: ${joined} &nbsp;·&nbsp; Experience: ${t.years_of_experience || 0} yrs</div>
                    </div>
                </div>
                <div style="display:flex;gap:.5rem">
                    <button data-remove="${item.id}" style="background:#fee2e2;color:#b91c1c;border:none;padding:.4rem .9rem;border-radius:6px;cursor:pointer;font-size:.8rem;font-weight:600">Remove</button>
                </div>
            </div>
        `;
    }).join('');

    // Bind remove button
    list.querySelectorAll('[data-remove]').forEach(btn => {
        btn.addEventListener('click', async () => {
            if (!confirm('Are you sure you want to remove this trainer from your facility?')) return;
            const id = btn.dataset.remove;
            const res = await gymApiFetch(`/api/v1/gyms/trainers/${id}/`, { method: 'DELETE' });
            if (res && (res.ok || res.status === 204)) {
                affiliatedTrainers = affiliatedTrainers.filter(t => t.id != id);
                renderAffiliatedTrainers();
            } else {
                alert('Could not remove trainer.');
            }
        });
    });
}

document.addEventListener('DOMContentLoaded', async () => {
    const loading = document.getElementById('loading-state');
    const errorState = document.getElementById('error-state');
    const content = document.getElementById('trainers-content');
    const select = document.getElementById('trainer-select');
    const form = document.getElementById('affiliateTrainerForm');

    // Default joined date to today
    document.getElementById('trainer-joined-date').value = new Date().toISOString().split('T')[0];

    try {
        // Fetch current gym
        const [meRes, gymsRes, trainersRes] = await Promise.all([
            gymApiFetch('/api/v1/auth/me/'),
            gymApiFetch('/api/v1/gyms/'),
            gymApiFetch('/api/v1/trainers/')
        ]);

        if (!gymsRes || !gymsRes.ok) throw new Error("Could not load gym profile.");

        const user = meRes && meRes.ok ? await meRes.json() : {};
        const gymsData = await gymsRes.json();
        const gyms = Array.isArray(gymsData) ? gymsData : (gymsData.results || []);
        const owned = gyms.find(g => g.owner === user.id || g.owner?.id === user.id) || gyms[0];

        if (!owned) {
            loading.hidden = true;
            errorState.hidden = false;
            errorState.innerHTML = 'Please <a href="/gym/profile/">create your gym profile</a> first before affiliating trainers.';
            return;
        }

        gymId = owned.id;

        // Populate trainer dropdown
        if (trainersRes && trainersRes.ok) {
            const allTrainersData = await trainersRes.json();
            const allTrainers = Array.isArray(allTrainersData) ? allTrainersData : (allTrainersData.results || []);
            select.innerHTML = '<option value="">-- Choose a coach --</option>' + allTrainers.map(t => {
                const name = t.name || t.email;
                return `<option value="${t.id}">${name} (${t.location || 'Remote'} · ${t.years_of_experience || 0} yrs exp)</option>`;
            }).join('');
        }

        // Fetch gym's trainers
        const affRes = await gymApiFetch(`/api/v1/gyms/${gymId}/trainers/`);
        if (affRes && affRes.ok) {
            const data = await affRes.json();
            affiliatedTrainers = Array.isArray(data) ? data : (data.results || []);
        }

        loading.hidden = true;
        content.hidden = false;
        renderAffiliatedTrainers();

    } catch (err) {
        loading.hidden = true;
        errorState.hidden = false;
        errorState.textContent = err.message || "Failed to load trainers.";
    }

    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const trainerId = select.value;
        const joinedDate = document.getElementById('trainer-joined-date').value || null;

        if (!trainerId || !gymId) return;

        const btn = document.getElementById('btn-affiliate');
        btn.disabled = true;

        try {
            const res = await gymApiFetch(`/api/v1/gyms/${gymId}/trainers/`, {
                method: 'POST',
                body: JSON.stringify({
                    trainer: parseInt(trainerId),
                    joined_at: joinedDate,
                    is_active: true
                })
            });

            if (!res || !res.ok) {
                const errData = res ? await res.json().catch(() => ({})) : {};
                throw new Error(Object.values(errData).flat().join(" ") || "Failed to affiliate trainer.");
            }

            const created = await res.json();
            affiliatedTrainers.unshift(created);
            renderAffiliatedTrainers();
            select.value = '';

        } catch (err) {
            alert(err.message || "Could not affiliate trainer.");
        } finally {
            btn.disabled = false;
        }
    });
});
