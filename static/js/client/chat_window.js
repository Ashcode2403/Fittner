import { apiFetch } from '/static/js/api.js';

let currentUserId = null;
let lastMessageId = null;
let pollInterval = null;

function renderMessage(msg) {
    const senderId = typeof msg.sender === 'object' ? msg.sender?.id : msg.sender;
    const isOwn = String(senderId) === String(currentUserId);
    const div = document.createElement('div');
    div.id = `msg-${msg.id}`;
    div.style.cssText = `display:flex;flex-direction:column;align-items:${isOwn ? 'flex-end' : 'flex-start'}`;
    div.innerHTML = `
        <div style="max-width:70%;background:${isOwn ? 'var(--gray-900)' : '#fff'};color:${isOwn ? '#fff' : 'inherit'};border:1px solid var(--gray-200);border-radius:12px;padding:.75rem 1rem;font-size:.875rem;line-height:1.5">
            ${msg.message ?? ''}
        </div>
        <span style="font-size:.7rem;color:var(--gray-400);margin-top:.25rem">${new Date(msg.created_at).toLocaleTimeString([], {hour:'2-digit',minute:'2-digit'})}</span>
    `;
    return div;
}

async function loadMessages() {
    const container = document.getElementById('messages-container');
    const res = await apiFetch(`/api/v1/messaging/conversations/${CONVERSATION_ID}/messages/`);
    if (!res || !res.ok) return;
    const data = await res.json();
    const messages = Array.isArray(data) ? data : (data.results || []);
    if (messages.length === 0) return;
    if (lastMessageId === messages.at(-1)?.id) return; // no new messages

    container.innerHTML = '';
    messages.forEach(m => container.appendChild(renderMessage(m)));
    lastMessageId = messages.at(-1)?.id;
    container.scrollTop = container.scrollHeight;
}

document.addEventListener('DOMContentLoaded', async () => {
    const loading = document.getElementById('loading-state');
    const chatContainer = document.getElementById('chat-container');

    // Get current user
    const meRes = await apiFetch('/api/v1/auth/me/');
    if (meRes && meRes.ok) {
        const me = await meRes.json();
        currentUserId = me.id;
    }

    await loadMessages();
    loading.hidden = true;
    chatContainer.hidden = false;

    // Poll every 5 seconds (WebSocket not available)
    pollInterval = setInterval(loadMessages, 5000);

    const input = document.getElementById('message-input');
    const sendBtn = document.getElementById('send-btn');

    async function sendMessage() {
        const content = input.value.trim();
        if (!content) return;
        sendBtn.disabled = true;
        const errorState = document.getElementById('chat-error');
        errorState.hidden = true;
        const res = await apiFetch(`/api/v1/messaging/conversations/${CONVERSATION_ID}/messages/`, {
            method: 'POST',
            body: JSON.stringify({ message: content }),
        });
        if (res && res.ok) {
            input.value = '';
            await loadMessages();
        } else {
            const error = res ? await res.json().catch(() => ({})) : {};
            errorState.textContent = error.detail
                || Object.values(error).flat().join(' ')
                || 'Message could not be sent.';
            errorState.hidden = false;
        }
        sendBtn.disabled = false;
        input.focus();
    }

    sendBtn.addEventListener('click', sendMessage);
    input.addEventListener('keydown', e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendMessage(); } });
});

window.addEventListener('beforeunload', () => clearInterval(pollInterval));
