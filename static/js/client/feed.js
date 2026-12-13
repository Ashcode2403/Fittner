import { apiFetch } from '/static/js/api.js';

let currentUserId = null;

function postCard(post) {
    const nestedAuthorName = [post.author?.first_name, post.author?.last_name].filter(Boolean).join(' ');
    const author = post.author_name || nestedAuthorName || post.author_email || 'User';
    const initials = author.charAt(0).toUpperCase();
    const card = document.createElement('div');
    card.id = `post-${post.id}`;
    card.style.cssText = 'background:#fff;border:1px solid var(--gray-200);border-radius:12px;padding:1.5rem;margin-bottom:1.25rem';
    card.innerHTML = `
        <div style="display:flex;align-items:center;gap:.75rem;margin-bottom:1rem">
            <div style="width:40px;height:40px;border-radius:50%;background:var(--gray-200);display:flex;align-items:center;justify-content:center;font-weight:700">${initials}</div>
            <div>
                <div style="font-weight:600">${author}</div>
                <div style="font-size:.75rem;color:var(--gray-400)">${new Date(post.created_at).toLocaleDateString()}</div>
            </div>
        </div>
        <p style="margin:0 0 1rem;line-height:1.6">${post.content}</p>
        ${post.image ? `<img src="${post.image}" style="width:100%;border-radius:8px;margin-bottom:1rem;max-height:400px;object-fit:cover">` : ''}
        <div style="display:flex;gap:1rem;align-items:center;padding-top:.75rem;border-top:1px solid var(--gray-100)">
            <button data-like="${post.id}" style="background:none;border:none;cursor:pointer;font-size:.875rem;color:var(--gray-600);display:flex;align-items:center;gap:.4rem">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="18" height="18"><path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"/></svg>
                <span id="like-count-${post.id}">${post.likes_count || 0}</span>
            </button>
            <button data-comments="${post.id}" style="background:none;border:none;cursor:pointer;font-size:.875rem;color:var(--gray-600);display:flex;align-items:center;gap:.4rem">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="18" height="18"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>
                ${post.comments_count || 0}
            </button>
            <button data-report="${post.id}" style="background:none;border:none;cursor:pointer;font-size:.75rem;color:var(--gray-400);margin-left:auto">Report</button>
        </div>
        <div id="comments-${post.id}" hidden style="margin-top:1rem;border-top:1px solid var(--gray-100);padding-top:1rem">
            <div id="comments-list-${post.id}"></div>
            <div style="display:flex;gap:.5rem;margin-top:.75rem">
                <input id="comment-input-${post.id}" placeholder="Write a comment..." style="flex:1;padding:.5rem .75rem;border:1px solid var(--gray-200);border-radius:8px;font-family:inherit;font-size:.875rem">
                <button data-send-comment="${post.id}" style="background:var(--gray-900);color:#fff;border:none;padding:.5rem .875rem;border-radius:8px;cursor:pointer;font-size:.875rem">Post</button>
            </div>
        </div>
    `;
    return card;
}

async function loadComments(postId) {
    const container = document.getElementById(`comments-list-${postId}`);
    container.innerHTML = '<span style="font-size:.875rem;color:var(--gray-400)">Loading...</span>';
    const res = await apiFetch(`/api/v1/feed/posts/${postId}/comments/`);
    if (!res || !res.ok) { container.innerHTML = '<span style="color:#ef4444;font-size:.875rem">Failed to load comments.</span>'; return; }
    const data = await res.json();
    const comments = Array.isArray(data) ? data : (data.results || []);
    if (comments.length === 0) { container.innerHTML = '<span style="font-size:.875rem;color:var(--gray-400)">No comments yet.</span>'; return; }
    container.innerHTML = comments.map(c => {
        const nestedAuthorName = [c.author?.first_name, c.author?.last_name].filter(Boolean).join(' ');
        const name = c.user_name || nestedAuthorName || c.user_email || 'User';
        return `<div style="font-size:.875rem;margin-bottom:.5rem"><strong>${name}</strong>: ${c.content}</div>`;
    }).join('');
}

document.addEventListener('DOMContentLoaded', async () => {
    const loading = document.getElementById('loading-state');
    const content = document.getElementById('feed-content');
    const errorState = document.getElementById('error-state');
    const postList = document.getElementById('post-list');
    const emptyMsg = document.getElementById('empty-msg');
    const createForm = document.getElementById('create-post-form');
    const postInput = document.getElementById('post-content');
    const postStatus = document.getElementById('post-status');
    const postSubmit = document.getElementById('post-submit');

    function appendPost(post, prepend = false) {
        const card = postCard(post);
        if (prepend) postList.prepend(card);
        else postList.appendChild(card);

        // Like
        card.querySelector(`[data-like="${post.id}"]`).addEventListener('click', async () => {
            const r = await apiFetch(`/api/v1/feed/posts/${post.id}/like/`, { method: 'POST' });
            if (r && r.ok) {
                const d = await r.json();
                document.getElementById(`like-count-${post.id}`).textContent = d.likes_count ?? '';
            }
        });

        // Comments toggle
        card.querySelector(`[data-comments="${post.id}"]`).addEventListener('click', () => {
            const section = document.getElementById(`comments-${post.id}`);
            if (section.hidden) { section.hidden = false; loadComments(post.id); }
            else section.hidden = true;
        });

        // Send comment
        card.querySelector(`[data-send-comment="${post.id}"]`).addEventListener('click', async () => {
            const input = document.getElementById(`comment-input-${post.id}`);
            const content = input.value.trim();
            if (!content) return;
            const r = await apiFetch(`/api/v1/feed/posts/${post.id}/comments/`, { method: 'POST', body: JSON.stringify({ content }) });
            if (r && r.ok) { input.value = ''; loadComments(post.id); }
        });

        // Report
        card.querySelector(`[data-report="${post.id}"]`).addEventListener('click', async () => {
            const reason = prompt('Reason for report:');
            if (!reason) return;
            await apiFetch('/api/v1/feed/reports/', { method: 'POST', body: JSON.stringify({ post: post.id, reason }) });
            alert('Report submitted.');
        });
    }

    try {
        const [meRes, res] = await Promise.all([
            apiFetch('/api/v1/auth/me/'),
            apiFetch('/api/v1/feed/posts/'),
        ]);
        if (!res) return;
        if (!res.ok) throw new Error('Failed to load feed.');

        if (meRes?.ok) {
            const me = await meRes.json();
            currentUserId = me.id;
        }

        const data = await res.json();
        const posts = Array.isArray(data) ? data : (data.results || []);
        loading.hidden = true;
        content.hidden = false;
        emptyMsg.hidden = posts.length !== 0;
        posts.forEach(post => appendPost(post));
    } catch (error) {
        loading.hidden = true;
        errorState.textContent = error.message || 'Failed to load feed.';
        errorState.hidden = false;
    }

    createForm.addEventListener('submit', async event => {
        event.preventDefault();
        const postContent = postInput.value.trim();
        if (!postContent) return;

        postSubmit.disabled = true;
        postStatus.hidden = true;
        try {
            const response = await apiFetch('/api/v1/feed/posts/', {
                method: 'POST',
                body: JSON.stringify({ content: postContent }),
            });
            if (!response?.ok) {
                const error = response ? await response.json().catch(() => ({})) : {};
                throw new Error(error.detail || 'Could not publish post.');
            }

            const created = await response.json();
            appendPost(created, true);
            postInput.value = '';
            content.hidden = false;
            emptyMsg.hidden = true;
        } catch (error) {
            postStatus.textContent = error.message || 'Could not publish post.';
            postStatus.hidden = false;
        } finally {
            postSubmit.disabled = false;
        }
    });
});
