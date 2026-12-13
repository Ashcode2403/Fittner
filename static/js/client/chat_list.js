import { apiFetch } from '/static/js/api.js';

document.addEventListener('DOMContentLoaded', async () => {
    const loading = document.getElementById('loading-state');
    const chatList = document.getElementById('chat-list');
    const emptyMsg = document.getElementById('empty-msg');

    const res = await apiFetch('/api/v1/messaging/conversations/');
    if (!res) return;
    loading.hidden = true;
    if (!res.ok) { chatList.innerHTML = '<p style="color:#ef4444">Failed to load conversations.</p>'; return; }

    const data = await res.json();
    const convos = Array.isArray(data) ? data : (data.results || []);

    if (convos.length === 0) { emptyMsg.hidden = false; return; }

    convos.forEach(c => {
        const other = (c.participant_details || []).find(p => p.id !== c.current_user_id) || {};
        const otherName = other.first_name ? `${other.first_name} ${other.last_name}` : (other.email || 'Participant');
        const lastMsg = c.last_message?.message || 'No messages yet';
        const unread = c.unread_count || 0;

        const card = document.createElement('a');
        card.href = `/clients/messages/${c.id}/`;
        card.style.cssText = 'display:flex;align-items:center;gap:1rem;background:#fff;border:1px solid var(--gray-200);border-radius:12px;padding:1.25rem;margin-bottom:.75rem;text-decoration:none;color:inherit';
        card.innerHTML = `
            <div style="width:48px;height:48px;border-radius:50%;background:var(--gray-200);display:flex;align-items:center;justify-content:center;font-weight:700;flex-shrink:0">${otherName.charAt(0).toUpperCase()}</div>
            <div style="flex:1;min-width:0">
                <div style="font-weight:600;margin-bottom:.25rem">${otherName}</div>
                <div style="font-size:.875rem;color:var(--gray-500);white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${lastMsg}</div>
            </div>
            ${unread > 0 ? `<span style="background:var(--gray-900);color:#fff;border-radius:999px;padding:.2rem .55rem;font-size:.75rem;font-weight:700">${unread}</span>` : ''}
        `;
        chatList.appendChild(card);
    });
});
