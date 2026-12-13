import { trainerApiFetch } from '/static/js/api.js';

document.addEventListener('DOMContentLoaded', async () => {
    const loading = document.getElementById('loading-state');
    const content = document.getElementById('notif-content');
    const errorState = document.getElementById('error-state');
    const list = document.getElementById('notif-list');
    const emptyMsg = document.getElementById('empty-msg');

    const res = await trainerApiFetch('/api/v1/notifications/');
    if (!res) return;
    loading.hidden = true;
    if (!res.ok) {
        errorState.hidden = false;
        errorState.textContent = 'Failed to load notifications.';
        return;
    }

    const data = await res.json();
    const notifications = Array.isArray(data) ? data : (data.results || []);
    content.hidden = false;

    function render() {
        list.innerHTML = '';
        emptyMsg.hidden = notifications.length > 0;
        notifications.forEach((notification) => {
            const item = document.createElement('div');
            item.style.cssText = `background:${notification.is_read ? '#fff' : '#f0f9ff'};border:1px solid var(--gray-200);border-radius:8px;padding:1rem 1.25rem;margin-bottom:.75rem;cursor:${notification.is_read ? 'default' : 'pointer'};display:flex;gap:1rem;align-items:flex-start`;
            const dot = document.createElement('span');
            dot.style.cssText = `width:8px;height:8px;border-radius:50%;background:${notification.is_read ? 'transparent' : '#3b82f6'};margin-top:.4rem;flex-shrink:0`;
            const details = document.createElement('div');
            details.style.flex = '1';
            const message = document.createElement('div');
            message.style.cssText = 'font-size:.875rem;margin-bottom:.25rem';
            message.textContent = notification.message || notification.notification_type;
            const createdAt = document.createElement('div');
            createdAt.style.cssText = 'font-size:.75rem;color:var(--gray-400)';
            createdAt.textContent = new Date(notification.created_at).toLocaleString();
            details.append(message, createdAt);
            item.append(dot, details);

            if (!notification.is_read) {
                item.addEventListener('click', async () => {
                    const response = await trainerApiFetch(`/api/v1/notifications/${notification.id}/`, {
                        method: 'PATCH',
                        body: JSON.stringify({ is_read: true }),
                    });
                    if (response?.ok) {
                        notification.is_read = true;
                        render();
                        updateNotificationDot();
                    }
                });
            }
            list.appendChild(item);
        });
    }

    function updateNotificationDot() {
        const dot = document.getElementById('notification-dot');
        if (dot) dot.style.display = notifications.some((item) => !item.is_read) ? '' : 'none';
    }

    render();
    updateNotificationDot();

    document.getElementById('mark-all-btn').addEventListener('click', async () => {
        const response = await trainerApiFetch('/api/v1/notifications/mark-all-read/', { method: 'POST' });
        if (!response?.ok) return;
        notifications.forEach((notification) => { notification.is_read = true; });
        render();
        updateNotificationDot();
    });
});