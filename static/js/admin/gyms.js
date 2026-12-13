import { adminApiFetch } from '/static/js/api.js';

let allGyms = [];

function renderGyms() {
    const body = document.getElementById('gyms-table-body');
    const empty = document.getElementById('empty-msg');

    const search = document.getElementById('gym-search').value.toLowerCase().trim();
    const typeFilter = document.getElementById('gym-filter-type').value;
    const verifiedFilter = document.getElementById('gym-filter-verified').value;

    const filtered = allGyms.filter(g => {
        const matchesSearch = !search || 
            (g.name && g.name.toLowerCase().includes(search)) ||
            (g.city && g.city.toLowerCase().includes(search)) ||
            (g.address && g.address.toLowerCase().includes(search));

        const matchesType = !typeFilter || g.gym_type === typeFilter;
        const matchesVerified = !verifiedFilter || String(g.is_verified) === verifiedFilter;

        return matchesSearch && matchesType && matchesVerified;
    });

    if (filtered.length === 0) {
        body.innerHTML = '';
        empty.hidden = false;
        return;
    }

    empty.hidden = true;
    body.innerHTML = filtered.map(g => {
        const verifiedTag = g.is_verified
            ? '<span style="background:#d1fae5;color:#065f46;padding:.2rem .6rem;border-radius:999px;font-size:.75rem;font-weight:600">✔ Verified</span>'
            : '<span style="background:#fef3c7;color:#92400e;padding:.2rem .6rem;border-radius:999px;font-size:.75rem;font-weight:600">Unverified</span>';

        return `
            <tr style="border-bottom:1px solid var(--gray-100)">
                <td style="padding:.875rem 1rem;font-weight:600">${g.name}</td>
                <td style="padding:.875rem 1rem;font-size:.875rem;color:var(--gray-600)">${g.gym_type?.replace(/_/g, ' ') || 'Gym'}</td>
                <td style="padding:.875rem 1rem;font-size:.875rem">${g.city || '—'}, ${g.state || ''}</td>
                <td style="padding:.875rem 1rem;font-size:.875rem;color:var(--gray-600)">${g.phone || g.email || '—'}</td>
                <td style="padding:.875rem 1rem">${verifiedTag}</td>
                <td style="padding:.875rem 1rem">
                    <a href="/clients/gyms/${g.id}/" target="_blank" style="background:var(--gray-900);color:#fff;padding:.35rem .75rem;border-radius:6px;text-decoration:none;font-size:.75rem;font-weight:500">Preview &nearr;</a>
                </td>
            </tr>
        `;
    }).join('');
}

document.addEventListener('DOMContentLoaded', async () => {
    const loading = document.getElementById('loading-state');
    const errorState = document.getElementById('error-state');
    const content = document.getElementById('gyms-content');

    document.getElementById('gym-search').addEventListener('input', renderGyms);
    document.getElementById('gym-filter-type').addEventListener('change', renderGyms);
    document.getElementById('gym-filter-verified').addEventListener('change', renderGyms);

    try {
        const res = await adminApiFetch('/api/v1/gyms/');
        if (!res) return;
        if (!res.ok) throw new Error("Could not load gyms directory.");

        const data = await res.json();
        allGyms = Array.isArray(data) ? data : (data.results || []);

        loading.hidden = true;
        content.hidden = false;
        renderGyms();

    } catch (err) {
        loading.hidden = true;
        errorState.hidden = false;
        errorState.textContent = err.message || "Failed to load gyms directory.";
    }
});
