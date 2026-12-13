import { trainerApiFetch } from '/static/js/api.js';

let myPosts = [];

function renderMyPosts() {
    const list = document.getElementById('my-posts-list');
    const empty = document.getElementById('my-posts-empty');

    if (myPosts.length === 0) {
        list.innerHTML = '';
        empty.hidden = false;
        return;
    }

    empty.hidden = true;
    list.innerHTML = myPosts.map(p => `
        <div id="post-card-${p.id}" style="background:#fff;border:1px solid var(--gray-200);border-radius:12px;padding:1.5rem">
            <div style="font-size:.75rem;color:var(--gray-400);margin-bottom:.5rem">${new Date(p.created_at).toLocaleDateString()}</div>
            <p id="post-text-${p.id}" style="margin:0 0 1rem;line-height:1.6">${p.content}</p>
            ${p.image ? `<img src="${p.image}" style="width:100%;border-radius:8px;margin-bottom:1rem;max-height:300px;object-fit:cover">` : ''}
            
            <!-- Inline Edit Field (hidden initially) -->
            <div id="edit-box-${p.id}" hidden style="margin-bottom:1rem">
                <textarea id="edit-input-${p.id}" rows="3" style="width:100%;box-sizing:border-box;padding:.6rem;border:1px solid var(--gray-200);border-radius:8px;font-family:inherit">${p.content}</textarea>
                <div style="display:flex;gap:.5rem;margin-top:.5rem">
                    <button data-save-edit="${p.id}" style="background:var(--gray-900);color:#fff;border:none;padding:.4rem .9rem;border-radius:6px;cursor:pointer;font-size:.8rem;font-weight:600">Save</button>
                    <button data-cancel-edit="${p.id}" style="border:1px solid var(--gray-200);background:#fff;padding:.4rem .9rem;border-radius:6px;cursor:pointer;font-size:.8rem">Cancel</button>
                </div>
            </div>

            <div style="display:flex;justify-content:space-between;align-items:center;border-top:1px solid var(--gray-100);padding-top:.75rem">
                <div style="font-size:.875rem;color:var(--gray-500)">
                    ❤️ ${p.likes_count || 0} likes &nbsp;·&nbsp; 💬 ${p.comments_count || 0} comments
                </div>
                <div style="display:flex;gap:.5rem">
                    <button data-edit-post="${p.id}" style="border:1px solid var(--gray-200);background:#fff;padding:.35rem .75rem;border-radius:6px;cursor:pointer;font-size:.8rem">Edit</button>
                    <button data-delete-post="${p.id}" style="border:none;background:#fee2e2;color:#b91c1c;padding:.35rem .75rem;border-radius:6px;cursor:pointer;font-size:.8rem;font-weight:500">Delete</button>
                </div>
            </div>
        </div>
    `).join('');

    // Bind Edit toggle
    list.querySelectorAll('[data-edit-post]').forEach(btn => {
        btn.addEventListener('click', () => {
            const id = btn.dataset.editPost;
            document.getElementById(`edit-box-${id}`).hidden = false;
            document.getElementById(`post-text-${id}`).hidden = true;
        });
    });

    // Cancel edit
    list.querySelectorAll('[data-cancel-edit]').forEach(btn => {
        btn.addEventListener('click', () => {
            const id = btn.dataset.cancelEdit;
            document.getElementById(`edit-box-${id}`).hidden = true;
            document.getElementById(`post-text-${id}`).hidden = false;
        });
    });

    // Save edit
    list.querySelectorAll('[data-save-edit]').forEach(btn => {
        btn.addEventListener('click', async () => {
            const id = btn.dataset.saveEdit;
            const content = document.getElementById(`edit-input-${id}`).value.trim();
            if (!content) return;
            const res = await trainerApiFetch(`/api/v1/feed/posts/${id}/`, {
                method: 'PATCH',
                body: JSON.stringify({ content })
            });
            if (res && res.ok) {
                const updated = await res.json();
                const idx = myPosts.findIndex(p => p.id == id);
                if (idx !== -1) myPosts[idx].content = updated.content;
                renderMyPosts();
            } else {
                alert('Could not update post.');
            }
        });
    });

    // Delete post
    list.querySelectorAll('[data-delete-post]').forEach(btn => {
        btn.addEventListener('click', async () => {
            if (!confirm('Are you sure you want to delete this post?')) return;
            const id = btn.dataset.deletePost;
            const res = await trainerApiFetch(`/api/v1/feed/posts/${id}/`, { method: 'DELETE' });
            if (res && (res.ok || res.status === 204)) {
                myPosts = myPosts.filter(p => p.id != id);
                renderMyPosts();
            } else {
                alert('Could not delete post.');
            }
        });
    });
}

document.addEventListener('DOMContentLoaded', async () => {
    const loading = document.getElementById('loading-state');
    const errorState = document.getElementById('error-state');
    const content = document.getElementById('my-posts-content');

    try {
        const [meRes, postsRes] = await Promise.all([
            trainerApiFetch('/api/v1/auth/me/'),
            trainerApiFetch('/api/v1/feed/posts/')
        ]);

        if (!postsRes || !postsRes.ok) throw new Error("Could not load posts.");

        const me = meRes && meRes.ok ? await meRes.json() : {};
        const data = await postsRes.json();
        const all = Array.isArray(data) ? data : (data.results || []);

        // Filter client-side by author
        myPosts = all.filter(p => p.author?.id === me.id || p.author === me.id);

        loading.hidden = true;
        content.hidden = false;
        renderMyPosts();

    } catch (err) {
        loading.hidden = true;
        errorState.hidden = false;
        errorState.textContent = err.message || "Failed to load your posts.";
    }
});
