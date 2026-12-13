import { trainerApiFetch, getToken } from '/static/js/api.js';

let posts = [];

function postCard(post) {
    const nestedAuthorName = [post.author?.first_name, post.author?.last_name]
        .filter(Boolean)
        .join(' ');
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
        <div style="display:flex;gap:1.25rem;align-items:center;padding-top:.75rem;border-top:1px solid var(--gray-100)">
            <button data-like="${post.id}" style="background:none;border:none;cursor:pointer;font-size:.875rem;color:var(--gray-600);display:flex;align-items:center;gap:.4rem">
                ❤️ <span id="like-count-${post.id}">${post.likes_count || 0}</span>
            </button>
            <button data-comments="${post.id}" style="background:none;border:none;cursor:pointer;font-size:.875rem;color:var(--gray-600);display:flex;align-items:center;gap:.4rem">
                💬 ${post.comments_count || 0}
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
    const res = await trainerApiFetch(`/api/v1/feed/posts/${postId}/comments/`);
    if (!res || !res.ok) { container.innerHTML = '<span style="color:#ef4444;font-size:.875rem">Failed to load comments.</span>'; return; }
    const data = await res.json();
    const comments = Array.isArray(data) ? data : (data.results || []);
    if (comments.length === 0) { container.innerHTML = '<span style="font-size:.875rem;color:var(--gray-400)">No comments yet.</span>'; return; }
    container.innerHTML = comments.map(c => {
        const nestedAuthorName = [c.author?.first_name, c.author?.last_name]
            .filter(Boolean)
            .join(' ');
        const name = c.user_name || nestedAuthorName || c.user_email || 'User';
        return `<div style="font-size:.875rem;margin-bottom:.5rem"><strong>${name}</strong>: ${c.content}</div>`;
    }).join('');
}

function bindPostEvents(card, post) {
    // Like
    card.querySelector(`[data-like="${post.id}"]`).addEventListener('click', async () => {
        const r = await trainerApiFetch(`/api/v1/feed/posts/${post.id}/like/`, { method: 'POST' });
        if (r && r.ok) {
            const d = await r.json();
            document.getElementById(`like-count-${post.id}`).textContent = d.likes_count ?? '';
        }
    });

    // Toggle comments
    card.querySelector(`[data-comments="${post.id}"]`).addEventListener('click', () => {
        const sec = document.getElementById(`comments-${post.id}`);
        if (sec.hidden) { sec.hidden = false; loadComments(post.id); }
        else sec.hidden = true;
    });

    // Send comment
    card.querySelector(`[data-send-comment="${post.id}"]`).addEventListener('click', async () => {
        const input = document.getElementById(`comment-input-${post.id}`);
        const content = input.value.trim();
        if (!content) return;
        const r = await trainerApiFetch(`/api/v1/feed/posts/${post.id}/comments/`, {
            method: 'POST',
            body: JSON.stringify({ content })
        });
        if (r && r.ok) { input.value = ''; loadComments(post.id); }
    });

    // Report
    card.querySelector(`[data-report="${post.id}"]`).addEventListener('click', async () => {
        const reason = prompt('Reason for report:');
        if (!reason) return;
        await trainerApiFetch('/api/v1/feed/reports/', { method: 'POST', body: JSON.stringify({ post: post.id, reason }) });
        alert('Report submitted.');
    });
}

document.addEventListener('DOMContentLoaded', async () => {
    const loading = document.getElementById('loading-state');
    const errorState = document.getElementById('error-state');
    const postList = document.getElementById('feed-posts-list');
    const form = document.getElementById('createPostForm');

    try {
        const res = await trainerApiFetch('/api/v1/feed/posts/');
        if (!res) return;
        if (!res.ok) throw new Error("Could not load feed.");

        const data = await res.json();
        posts = Array.isArray(data) ? data : (data.results || []);

        loading.hidden = true;
        posts.forEach(p => {
            const card = postCard(p);
            postList.appendChild(card);
            bindPostEvents(card, p);
        });

    } catch (err) {
        loading.hidden = true;
        errorState.hidden = false;
        errorState.textContent = err.message || "Failed to load feed.";
    }

    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const content = document.getElementById('post-content-input').value.trim();
        const imgInput = document.getElementById('post-image-input');
        if (!content) return;

        const btn = document.getElementById('btn-submit-post');
        btn.disabled = true;

        try {
            let res;
            if (imgInput.files && imgInput.files[0]) {
                const formData = new FormData();
                formData.append('content', content);
                formData.append('image', imgInput.files[0]);
                const token = getToken();
                res = await fetch('/api/v1/feed/posts/', {
                    method: 'POST',
                    headers: { 'Authorization': `Bearer ${token}` },
                    body: formData
                });
            } else {
                res = await trainerApiFetch('/api/v1/feed/posts/', {
                    method: 'POST',
                    body: JSON.stringify({ content })
                });
            }

            if (!res || !res.ok) throw new Error("Could not publish post.");
            const created = await res.json();
            form.reset();
            const card = postCard(created);
            postList.prepend(card);
            bindPostEvents(card, created);

        } catch (err) {
            alert(err.message || "Failed to create post.");
        } finally {
            btn.disabled = false;
        }
    });
});
