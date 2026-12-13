import { apiFetch } from '/static/js/api.js';

document.addEventListener('DOMContentLoaded', async () => {
    const loading = document.getElementById('loading-state');
    const content = document.getElementById('notif-content');
    const errorState = document.getElementById('error-state');
    const list = document.getElementById('notif-list');
    const emptyMsg = document.getElementById('empty-msg');

    const res = await apiFetch('/api/v1/notifications/');
    if (!res) return;
    loading.hidden = true;
    if (!res.ok) { errorState.hidden = false; errorState.textContent = 'Failed to load notifications.'; return; }

    const data = await res.json();
    let notifications = Array.isArray(data) ? data : (data.results || []);
    content.hidden = false;

    function render() {
        list.innerHTML = '';
        if (notifications.length === 0) { emptyMsg.hidden = false; return; }
        notifications.forEach(n => {
            const card = document.createElement('div');
            card.style.cssText = `background:${n.is_read ? '#fff' : '#f0f9ff'};border:1px solid var(--gray-200);border-radius:12px;padding:1rem 1.25rem;margin-bottom:.75rem;cursor:pointer;display:flex;gap:1rem;align-items:flex-start`;
            card.innerHTML = `
                <div style="width:8px;height:8px;border-radius:50%;background:${n.is_read ? 'transparent' : '#3b82f6'};margin-top:.4rem;flex-shrink:0"></div>
                <div style="flex:1">
                    <div style="font-size:.875rem;margin-bottom:.25rem">${n.message || n.notification_type}</div>
                    <div style="font-size:.75rem;color:var(--gray-400)">${new Date(n.created_at).toLocaleString()}</div>
                </div>
            `;
            if (!n.is_read) {
                card.addEventListener('click', async () => {
                    await apiFetch(`/api/v1/notifications/${n.id}/`, {
                        method: 'PATCH',
                        body: JSON.stringify({ is_read: true }),
                    });
                    n.is_read = true;
                    render();
                    // Update notification dot
                    const dot = document.getElementById('notification-dot');
                    if (dot && !notifications.some(x => !x.is_read)) dot.style.display = 'none';
                });
            }
            list.appendChild(card);
        });
    }

    render();

    document.getElementById('mark-all-btn').addEventListener('click', async () => {
        await apiFetch('/api/v1/notifications/mark-all-read/', { method: 'POST' });
        notifications.forEach(n => n.is_read = true);
        render();
        const dot = document.getElementById('notification-dot');
        if (dot) dot.style.display = 'none';
    });
});
