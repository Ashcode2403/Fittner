import { adminApiFetch } from '/static/js/api.js';

let allTrainers = [];

function renderTrainers() {
    const body = document.getElementById('trainers-table-body');
    const empty = document.getElementById('empty-msg');

    const search = document.getElementById('trainer-search').value.toLowerCase().trim();
    const verifiedFilter = document.getElementById('trainer-filter-verified').value;

    const filtered = allTrainers.filter(t => {
        const name = (t.name || '').toLowerCase();
        const email = (t.email || '').toLowerCase();
        const loc = (t.location || '').toLowerCase();

        const matchesSearch = !search || name.includes(search) || email.includes(search) || loc.includes(search);
        const matchesVerified = !verifiedFilter || String(t.is_verified) === verifiedFilter;

        return matchesSearch && matchesVerified;
    });

    if (filtered.length === 0) {
        body.innerHTML = '';
        empty.hidden = false;
        return;
    }

    empty.hidden = true;
    body.innerHTML = filtered.map(t => {
        const verifiedTag = t.is_verified
            ? '<span style="background:#d1fae5;color:#065f46;padding:.2rem .6rem;border-radius:999px;font-size:.75rem;font-weight:600">✔ Verified</span>'
            : '<span style="background:#fef3c7;color:#92400e;padding:.2rem .6rem;border-radius:999px;font-size:.75rem;font-weight:600">Unverified</span>';

        return `
            <tr style="border-bottom:1px solid var(--gray-100)">
                <td style="padding:.875rem 1rem">
                    <div style="font-weight:600">${t.name || 'Trainer'}</div>
                    <div style="font-size:.75rem;color:var(--gray-500)">${t.email || ''}</div>
                </td>
                <td style="padding:.875rem 1rem;font-size:.875rem">${t.location || 'Remote'}</td>
                <td style="padding:.875rem 1rem;font-size:.875rem">${t.years_of_experience || 0} yrs</td>
                <td style="padding:.875rem 1rem;font-size:.875rem;font-weight:600">${t.consultation_fee ? `$${t.consultation_fee}` : '$0.00'}</td>
                <td style="padding:.875rem 1rem">${verifiedTag}</td>
                <td style="padding:.875rem 1rem">
                    <a href="/clients/trainers/${t.id}/" target="_blank" style="background:var(--gray-900);color:#fff;padding:.35rem .75rem;border-radius:6px;text-decoration:none;font-size:.75rem;font-weight:500">Preview &nearr;</a>
                </td>
            </tr>
        `;
    }).join('');
}

document.addEventListener('DOMContentLoaded', async () => {
    const loading = document.getElementById('loading-state');
    const errorState = document.getElementById('error-state');
    const content = document.getElementById('trainers-content');

    document.getElementById('trainer-search').addEventListener('input', renderTrainers);
    document.getElementById('trainer-filter-verified').addEventListener('change', renderTrainers);

    try {
        const res = await adminApiFetch('/api/v1/trainers/');
        if (!res) return;
        if (!res.ok) throw new Error("Could not load trainers directory.");

        const data = await res.json();
        allTrainers = Array.isArray(data) ? data : (data.results || []);

        loading.hidden = true;
        content.hidden = false;
        renderTrainers();

    } catch (err) {
        loading.hidden = true;
        errorState.hidden = false;
        errorState.textContent = err.message || "Failed to load trainers directory.";
    }
});
