import { adminApiFetch } from '/static/js/api.js';

let posts = [];

function renderPosts() {
    const list = document.getElementById('posts-moderation-list');
    const empty = document.getElementById('empty-msg');

    if (posts.length === 0) {
        list.innerHTML = '';
        empty.hidden = false;
        return;
    }

    empty.hidden = true;
    list.innerHTML = posts.map(p => {
        const author = p.author?.first_name ? `${p.author.first_name} ${p.author.last_name}` : (p.author?.email || 'User');
        const role = p.author?.role || 'Member';

        return `
            <div id="mod-post-${p.id}" style="background:#fff;border:1px solid var(--gray-200);border-radius:12px;padding:1.5rem">
                <div style="display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:.75rem">
                    <div>
                        <span style="font-weight:600">${author}</span>
                        <span style="background:var(--gray-100);color:var(--gray-600);padding:.15rem .5rem;border-radius:4px;font-size:.7rem;margin-left:.5rem">${role}</span>
                        <div style="font-size:.75rem;color:var(--gray-400);margin-top:.2rem">${new Date(p.created_at).toLocaleString()}</div>
                    </div>
                    <button data-delete-post="${p.id}" style="background:#fee2e2;color:#b91c1c;border:none;padding:.4rem .9rem;border-radius:6px;cursor:pointer;font-size:.8rem;font-weight:600">Delete Post</button>
                </div>
                <p style="margin:0 0 1rem;line-height:1.6;color:var(--gray-800)">${p.content}</p>
                ${p.image ? `<img src="${p.image}" style="width:100%;max-height:260px;object-fit:cover;border-radius:8px;margin-bottom:1rem">` : ''}
                <div style="font-size:.8rem;color:var(--gray-500)">
                    ❤️ ${p.likes_count || 0} Likes &nbsp;·&nbsp; 💬 ${p.comments_count || 0} Comments
                </div>
            </div>
        `;
    }).join('');

    // Bind delete buttons
    list.querySelectorAll('[data-delete-post]').forEach(btn => {
        btn.addEventListener('click', async () => {
            if (!confirm('Are you sure you want to remove this post from the platform?')) return;
            const id = btn.dataset.deletePost;
            const res = await adminApiFetch(`/api/v1/feed/posts/${id}/`, { method: 'DELETE' });
            if (res && (res.ok || res.status === 204)) {
                posts = posts.filter(item => item.id != id);
                renderPosts();
            } else {
                alert('Could not delete post.');
            }
        });
    });
}

document.addEventListener('DOMContentLoaded', async () => {
    const loading = document.getElementById('loading-state');
    const errorState = document.getElementById('error-state');
    const content = document.getElementById('moderation-content');

    try {
        const res = await adminApiFetch('/api/v1/feed/posts/');
        if (!res) return;
        if (!res.ok) throw new Error("Could not load feed posts.");

        const data = await res.json();
        posts = Array.isArray(data) ? data : (data.results || []);

        loading.hidden = true;
        content.hidden = false;
        renderPosts();

    } catch (err) {
        loading.hidden = true;
        errorState.hidden = false;
        errorState.textContent = err.message || "Failed to load moderation queue.";
    }
});
