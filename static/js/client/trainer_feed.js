/**
 * trainer_feed.js
 * Loads and renders posts authored by the currently-viewed trainer.
 * Relies on `trainerId` being set as a global var in the template before this module loads.
 * API: GET /api/v1/feed/posts/?author=<userId>
 *      The trainer's user ID is obtained from GET /api/v1/trainers/discover/<trainerId>/
 */

(async () => {
    const feedLoading = document.getElementById('trainer-feed-loading');
    const feedEmpty   = document.getElementById('trainer-feed-empty');
    const feedList    = document.getElementById('trainer-feed-list');

    if (!feedLoading || !feedList) return;  // Guard: elements must exist

    // ── Auth helpers ──────────────────────────────────────────────────────────
    function getToken() {
        return localStorage.getItem('access_token') || sessionStorage.getItem('access_token');
    }

    async function apiFetch(url, opts = {}) {
        const token = getToken();
        const headers = { 'Content-Type': 'application/json', ...(opts.headers || {}) };
        if (token) headers['Authorization'] = `Bearer ${token}`;
        return fetch(url, { ...opts, headers });
    }

    // ── Helpers ───────────────────────────────────────────────────────────────
    function timeAgo(dateStr) {
        const diff = Date.now() - new Date(dateStr).getTime();
        const mins  = Math.floor(diff / 60000);
        const hours = Math.floor(mins  / 60);
        const days  = Math.floor(hours / 24);
        if (days  > 0) return `${days}d ago`;
        if (hours > 0) return `${hours}h ago`;
        if (mins  > 0) return `${mins}m ago`;
        return 'just now';
    }

    function mediaUrl(value) {
        if (!value) return '';
        try {
            return new URL(value, window.location.origin).href;
        } catch (_) {
            return '';
        }
    }

    function buildPostCard(post) {
        const avatar = post.author_photo || post.author?.profile_photo
            || `https://ui-avatars.com/api/?name=${encodeURIComponent(post.author_name || 'T')}&size=38&background=e5e7eb&color=374151`;
        const authorName = post.author_name || post.author?.name || 'Trainer';
        const postImage = mediaUrl(post.image);

        const card = document.createElement('article');
        card.className = 'feed-post-card';

        card.innerHTML = `
            <header class="feed-post-head">
                <img src="${avatar}" alt="${authorName}">
                <div>
                    <h4 class="post-author-name"></h4>
                    <p>${timeAgo(post.created_at)}</p>
                </div>
            </header>
            <div class="feed-post-body">${post.content || ''}</div>
            ${postImage ? `<img class="feed-post-img" src="${postImage}" alt="Post image">` : ''}
            <footer class="feed-post-actions">
                <button class="feed-action-btn like-btn" data-post-id="${post.id}" data-liked="false">
                    ❤ <span class="like-count">${post.likes_count || 0}</span>
                </button>
                <button class="feed-action-btn comment-toggle-btn" data-post-id="${post.id}">
                    💬 Comment
                </button>
                <button class="feed-action-btn report-btn" data-post-id="${post.id}" style="margin-left:auto">
                    ⚑ Report
                </button>
            </footer>
            <div class="feed-comment-section" id="comments-${post.id}" style="display:none;margin-top:.75rem;">
                <div class="feed-comment-list" id="comment-list-${post.id}" style="font-size:.85rem;color:var(--gray-700);margin-bottom:.5rem"></div>
                <div style="display:flex;gap:.5rem">
                    <input class="feed-comment-input" id="comment-input-${post.id}" type="text" placeholder="Write a comment…"
                        style="flex:1;padding:.4rem .75rem;border:1px solid var(--gray-200);border-radius:8px;font-size:.85rem;font-family:inherit">
                    <button class="feed-action-btn comment-submit-btn" data-post-id="${post.id}">Send</button>
                </div>
            </div>
        `;

        const authorLabel = card.querySelector('.post-author-name');
        if (post.author_trainer_id) {
            const profileLink = document.createElement('a');
            profileLink.href = `/clients/trainers/${post.author_trainer_id}/`;
            profileLink.textContent = authorName;
            profileLink.style.cssText = 'color:inherit;text-decoration:none';
            authorLabel.appendChild(profileLink);
        } else {
            authorLabel.textContent = authorName;
        }

        // ── Like ──────────────────────────────────────────────────────────────
        const likeBtn = card.querySelector('.like-btn');
        likeBtn.addEventListener('click', async () => {
            const postId  = likeBtn.dataset.postId;
            const isLiked = likeBtn.dataset.liked === 'true';
            const method  = isLiked ? 'DELETE' : 'POST';
            const res = await apiFetch(`/api/v1/feed/posts/${postId}/like/`, { method });
            if (res && (res.ok || res.status === 400)) {
                const countEl = likeBtn.querySelector('.like-count');
                const current = parseInt(countEl.textContent, 10);
                if (!isLiked) {
                    likeBtn.dataset.liked = 'true';
                    likeBtn.classList.add('liked');
                    countEl.textContent = current + 1;
                } else {
                    likeBtn.dataset.liked = 'false';
                    likeBtn.classList.remove('liked');
                    countEl.textContent = Math.max(0, current - 1);
                }
            }
        });

        // ── Comments toggle ───────────────────────────────────────────────────
        const commentToggle = card.querySelector('.comment-toggle-btn');
        const commentSection = card.querySelector(`#comments-${post.id}`);
        const commentList    = card.querySelector(`#comment-list-${post.id}`);
        commentToggle.addEventListener('click', async () => {
            const visible = commentSection.style.display !== 'none';
            commentSection.style.display = visible ? 'none' : 'block';
            if (!visible && commentList.innerHTML === '') {
                // Load comments
                const r = await apiFetch(`/api/v1/feed/posts/${post.id}/comments/`);
                if (r && r.ok) {
                    const data = await r.json();
                    const comments = Array.isArray(data) ? data : (data.results || []);
                    if (comments.length === 0) {
                        commentList.textContent = 'No comments yet.';
                    } else {
                        commentList.innerHTML = comments.map(c =>
                            `<div style="padding:.3rem 0;border-bottom:1px solid var(--gray-100)">
                                <strong>${c.user_name || c.user?.email || 'User'}</strong>: ${c.content}
                             </div>`
                        ).join('');
                    }
                }
            }
        });

        // ── Comment submit ────────────────────────────────────────────────────
        const submitBtn   = card.querySelector('.comment-submit-btn');
        const commentInput = card.querySelector(`#comment-input-${post.id}`);
        submitBtn.addEventListener('click', async () => {
            const content = commentInput.value.trim();
            if (!content) return;
            const r = await apiFetch(`/api/v1/feed/posts/${post.id}/comments/`, {
                method: 'POST',
                body: JSON.stringify({ content }),
            });
            if (r && r.ok) {
                commentInput.value = '';
                const newComment = await r.json();
                const token = getToken();
                let me = {};
                try { me = JSON.parse(localStorage.getItem('current_user') || '{}'); } catch (_) {}
                commentList.innerHTML += `
                    <div style="padding:.3rem 0;border-bottom:1px solid var(--gray-100)">
                        <strong>${me.email || 'You'}</strong>: ${newComment.content || content}
                    </div>`;
            }
        });

        // ── Report ────────────────────────────────────────────────────────────
        const reportBtn = card.querySelector('.report-btn');
        reportBtn.addEventListener('click', async () => {
            const reason = prompt('Reason for reporting this post? (spam / harassment / inappropriate / false_information)');
            if (!reason) return;
            const r = await apiFetch('/api/v1/feed/reports/', {
                method: 'POST',
                body: JSON.stringify({ post: post.id, reason }),
            });
            alert(r && r.ok ? 'Report submitted. Thank you.' : 'Could not submit report.');
        });

        return card;
    }

    // ── Main fetch ────────────────────────────────────────────────────────────
    try {
        // Wait a tick so that trainerId is definitely set (script loads after base script tag)
        await new Promise(r => setTimeout(r, 50));

        if (!window.trainerId) {
            feedLoading.style.display = 'none';
            feedEmpty.style.display = 'block';
            return;
        }

        // First, get the trainer's user ID from the discover endpoint
        const trainerRes = await apiFetch(`/api/v1/trainers/discover/${window.trainerId}/`);
        if (!trainerRes || !trainerRes.ok) {
            feedLoading.style.display = 'none';
            return;
        }
        const trainerData = await trainerRes.json();
        const authorUserId = trainerData.user; // injected by TrainerDetailSerializer

        if (!authorUserId) {
            // Fallback: just try fetching all posts without filter (degrades gracefully)
            feedLoading.style.display = 'none';
            feedEmpty.style.display = 'block';
            return;
        }

        // Fetch posts filtered by that author user ID
        const postsRes = await apiFetch(`/api/v1/feed/posts/?author=${authorUserId}`);
        feedLoading.style.display = 'none';

        if (!postsRes || !postsRes.ok) {
            feedEmpty.style.display = 'block';
            return;
        }

        const data = await postsRes.json();
        const posts = Array.isArray(data) ? data : (data.results || []);

        if (posts.length === 0) {
            feedEmpty.style.display = 'block';
            return;
        }

        posts.forEach(post => feedList.appendChild(buildPostCard(post)));
    } catch (err) {
        console.error('[trainer_feed] Error loading feed:', err);
        feedLoading.style.display = 'none';
        feedEmpty.style.display = 'block';
    }
})();
