import { trainerApiFetch } from '/static/js/api.js';

let services = [];

function renderServices() {
    const list = document.getElementById('services-list');
    const empty = document.getElementById('services-empty');

    if (services.length === 0) {
        list.innerHTML = '';
        empty.hidden = false;
        return;
    }

    empty.hidden = true;
    list.innerHTML = services.map(s => `
        <div class="service-card" style="background:#fff;border:1px solid var(--gray-200);border-radius:12px;padding:1.25rem;display:flex;justify-content:space-between;align-items:flex-start;gap:1rem;flex-wrap:wrap">
            <div style="flex:1">
                <div style="display:flex;align-items:center;gap:.75rem;margin-bottom:.35rem">
                    <h4 style="margin:0;font-size:1.1rem">${s.name}</h4>
                    <span style="background:${s.is_active ? '#d1fae5;color:#065f46' : '#f3f4f6;color:#6b7280'};padding:.15rem .5rem;border-radius:999px;font-size:.7rem;font-weight:600">${s.is_active ? 'Active' : 'Inactive'}</span>
                </div>
                <div style="font-size:.875rem;color:var(--gray-600);margin-bottom:.5rem">💰 $${s.price} &nbsp;·&nbsp; ⏱️ ${s.duration_minutes} minutes</div>
                <p style="margin:0;font-size:.875rem;color:var(--gray-700)">${s.description || 'No description'}</p>
            </div>
            <div style="display:flex;gap:.5rem">
                <button data-edit="${s.id}" style="border:1px solid var(--gray-200);background:#fff;padding:.4rem .8rem;border-radius:6px;cursor:pointer;font-size:.8rem;font-weight:500">Edit</button>
                <button data-delete="${s.id}" style="border:none;background:#fee2e2;color:#b91c1c;padding:.4rem .8rem;border-radius:6px;cursor:pointer;font-size:.8rem;font-weight:500">Delete</button>
            </div>
        </div>
    `).join('');

    // Bind Edit
    list.querySelectorAll('[data-edit]').forEach(btn => {
        btn.addEventListener('click', () => {
            const id = btn.dataset.edit;
            const s = services.find(item => item.id == id);
            if (!s) return;
            document.getElementById('service-id').value = s.id;
            document.getElementById('svc-name').value = s.name;
            document.getElementById('svc-price').value = s.price;
            document.getElementById('svc-duration').value = s.duration_minutes;
            document.getElementById('svc-desc').value = s.description || '';
            document.getElementById('svc-active').checked = s.is_active;
            document.getElementById('form-title').textContent = 'Edit Service';
            document.getElementById('btn-cancel-edit').hidden = false;
            window.scrollTo({ top: 0, behavior: 'smooth' });
        });
    });

    // Bind Delete
    list.querySelectorAll('[data-delete]').forEach(btn => {
        btn.addEventListener('click', async () => {
            if (!confirm('Are you sure you want to delete this service?')) return;
            const id = btn.dataset.delete;
            const res = await trainerApiFetch(`/api/v1/trainers/services/${id}/`, { method: 'DELETE' });
            if (res && (res.ok || res.status === 204)) {
                services = services.filter(s => s.id != id);
                renderServices();
            } else {
                alert('Could not delete service. It may be linked to active bookings.');
            }
        });
    });
}

function resetForm() {
    document.getElementById('serviceForm').reset();
    document.getElementById('service-id').value = '';
    document.getElementById('svc-active').checked = true;
    document.getElementById('form-title').textContent = 'Add New Training Service';
    document.getElementById('btn-cancel-edit').hidden = true;
}

document.addEventListener('DOMContentLoaded', async () => {
    const loading = document.getElementById('loading-state');
    const errorState = document.getElementById('error-state');
    const content = document.getElementById('services-content');
    const form = document.getElementById('serviceForm');

    document.getElementById('btn-cancel-edit').addEventListener('click', resetForm);

    try {
        const res = await trainerApiFetch('/api/v1/trainers/services/');
        if (!res) return;
        if (!res.ok) throw new Error("Could not load services.");

        const data = await res.json();
        services = Array.isArray(data) ? data : (data.results || []);

        loading.hidden = true;
        content.hidden = false;
        renderServices();

    } catch (err) {
        loading.hidden = true;
        errorState.hidden = false;
        errorState.textContent = err.message || "Failed to load services.";
    }

    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const id = document.getElementById('service-id').value;
        const name = document.getElementById('svc-name').value.trim();
        const price = document.getElementById('svc-price').value;
        const duration_minutes = parseInt(document.getElementById('svc-duration').value);
        const description = document.getElementById('svc-desc').value.trim();
        const is_active = document.getElementById('svc-active').checked;

        const payload = { name, price, duration_minutes, description, is_active };

        const saveBtn = document.getElementById('btn-save-svc');
        saveBtn.disabled = true;

        try {
            if (id) {
                // Update
                const res = await trainerApiFetch(`/api/v1/trainers/services/${id}/`, {
                    method: 'PUT',
                    body: JSON.stringify(payload)
                });
                if (!res || !res.ok) throw new Error("Failed to update service.");
                const updated = await res.json();
                const idx = services.findIndex(s => s.id == id);
                if (idx !== -1) services[idx] = updated;
            } else {
                // Create
                const res = await trainerApiFetch('/api/v1/trainers/services/', {
                    method: 'POST',
                    body: JSON.stringify(payload)
                });
                if (!res || !res.ok) throw new Error("Failed to create service.");
                const created = await res.json();
                services.unshift(created);
            }

            resetForm();
            renderServices();

        } catch (err) {
            alert(err.message || "An error occurred.");
        } finally {
            saveBtn.disabled = false;
        }
    });
});
