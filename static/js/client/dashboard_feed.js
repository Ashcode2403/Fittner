/**
 * dashboard_feed.js
 * Dynamically loads:
 *   - Feed posts from /api/v1/feed/posts/ (from trainers & gyms)
 *   - Upcoming bookings sidebar from /api/v1/bookings/
 *   - Suggested trainers sidebar from /api/v1/trainers/discover/
 *   - Dashboard stats (upcoming sessions, completed sessions, feed posts today)
 */

(async () => {
    // ── Auth helpers ──────────────────────────────────────────────────────────
    function getToken() {
        return localStorage.getItem('access_token') || sessionStorage.getItem('access_token');
    }

    async function apiFetch(url, opts = {}) {
        let token = getToken();
        if (!token) { window.location.replace('/client/login/'); return null; }

        const headers = { 'Content-Type': 'application/json', ...opts.headers, 'Authorization': `Bearer ${token}` };
        let res = await fetch(url, { ...opts, headers });

        if (res.status === 401) {
            // Try refresh
            const refresh = localStorage.getItem('refresh_token') || sessionStorage.getItem('refresh_token');
            if (refresh) {
                const rr = await fetch('/api/v1/auth/token/refresh/', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ refresh }),
                });
                if (rr.ok) {
                    const data = await rr.json();
                    token = data.access;
                    localStorage.setItem('access_token', token);
                    headers['Authorization'] = `Bearer ${token}`;
                    res = await fetch(url, { ...opts, headers });
                }
            }
        }
        return res;
    }

    // ── Helpers ───────────────────────────────────────────────────────────────
    function timeAgo(dateStr) {
        const diff  = Date.now() - new Date(dateStr).getTime();
        const mins  = Math.floor(diff / 60000);
        const hours = Math.floor(mins  / 60);
        const days  = Math.floor(hours / 24);
        if (days  > 0) return `${days}d ago`;
        if (hours > 0) return `${hours}h ago`;
        if (mins  > 0) return `${mins}m ago`;
        return 'just now';
    }

    function formatDate(dateStr) {
        const d = new Date(dateStr);
        return d.toLocaleDateString(undefined, { weekday: 'short', month: 'short', day: 'numeric' });
    }

    function roleLabel(post) {
        const role = post.author_role || '';
        if (role === 'TRAINER') return 'Certified Trainer';
        if (role === 'GYM')     return 'Partner Gym';
        return 'Community Member';
    }

    // ── Build post card ───────────────────────────────────────────────────────
    function buildPostCard(post) {
        const avatar = post.author_photo || post.author?.profile_photo
            || `https://ui-avatars.com/api/?name=${encodeURIComponent(post.author_name || 'U')}&size=42&background=e5e7eb&color=374151`;
        const name = post.author_name || post.author?.name || 'Community Member';

        const card = document.createElement('article');
        card.className = 'post-card';
        card.innerHTML = `
            <header class="post-head">
                <img src="${avatar}" alt="${name}">
                <div>
                    <h3><span class="post-author-name"></span></h3>
                    <p>${roleLabel(post)} · ${timeAgo(post.created_at)}</p>
                </div>
                <button class="more-button" type="button" aria-label="More options" data-post-id="${post.id}">
                    <svg viewBox="0 0 24 24" fill="currentColor" width="18" height="18">
                        <circle cx="5" cy="12" r="1.5"/><circle cx="12" cy="12" r="1.5"/><circle cx="19" cy="12" r="1.5"/>
                    </svg>
                </button>
            </header>
            <div class="post-body">${post.content || ''}</div>
            ${post.image ? `<img class="post-img" src="${post.image}" alt="Post image">` : ''}
            <footer class="post-actions">
                <button class="post-action like-btn" type="button" data-post-id="${post.id}" data-liked="false">
                    <svg viewBox="0 0 24 24" fill="none" width="16" height="16"><path d="M12 21s-7.5-4.6-10-9.2C.5 8.4 2.3 5 6 5c2 0 3.4 1 6 3.5C14.6 6 16 5 18 5c3.7 0 5.5 3.4 4 6.8-2.5 4.6-10 9.2-10 9.2Z" stroke="currentColor" stroke-width="1.5"/></svg>
                    <span class="like-count">${post.likes_count || 0}</span>
                </button>
                <button class="post-action comment-toggle-btn" type="button" data-post-id="${post.id}">
                    <svg viewBox="0 0 24 24" fill="none" width="16" height="16"><path d="M21 11.5a8.4 8.4 0 0 1-8.4 8.4H4l2.1-4.2A8.4 8.4 0 1 1 21 11.5Z" stroke="currentColor" stroke-width="1.5"/></svg>
                    <span>${post.comments_count || 0}</span>
                </button>
                <button class="post-action report-btn" type="button" data-post-id="${post.id}" style="margin-left:auto">
                    ⚑ Report
                </button>
            </footer>
            <div class="feed-comment-section" id="dash-comments-${post.id}" style="display:none">
                <div class="feed-comment-list" id="dash-comment-list-${post.id}"></div>
                <div style="display:flex;gap:.5rem;margin-top:.5rem">
                    <input type="text" id="dash-comment-input-${post.id}" placeholder="Write a comment…"
                        style="flex:1;padding:.4rem .75rem;border:1px solid var(--gray-200);border-radius:8px;font-size:.85rem;font-family:inherit">
                    <button class="post-action comment-submit-btn" type="button" data-post-id="${post.id}">Send</button>
                </div>
            </div>
        `;

        const authorName = card.querySelector('.post-author-name');
        if (post.author_role === 'TRAINER' && post.author_trainer_id) {
            const profileLink = document.createElement('a');
            profileLink.href = `/clients/trainers/${post.author_trainer_id}/`;
            profileLink.textContent = name;
            profileLink.style.cssText = 'color:inherit;text-decoration:none';
            authorName.appendChild(profileLink);
        } else {
            authorName.textContent = name;
        }

        // Like
        const likeBtn = card.querySelector('.like-btn');
        likeBtn.addEventListener('click', async () => {
            const isLiked = likeBtn.dataset.liked === 'true';
            const method  = isLiked ? 'DELETE' : 'POST';
            const r = await apiFetch(`/api/v1/feed/posts/${post.id}/like/`, { method });
            if (r) {
                const countEl = likeBtn.querySelector('.like-count');
                const cur = parseInt(countEl.textContent, 10);
                if (!isLiked) {
                    likeBtn.dataset.liked = 'true';
                    likeBtn.classList.add('liked');
                    countEl.textContent = cur + 1;
                } else {
                    likeBtn.dataset.liked = 'false';
                    likeBtn.classList.remove('liked');
                    countEl.textContent = Math.max(0, cur - 1);
                }
            }
        });

        // Comment toggle + load
        const commentSection = card.querySelector(`#dash-comments-${post.id}`);
        const commentList    = card.querySelector(`#dash-comment-list-${post.id}`);
        card.querySelector('.comment-toggle-btn').addEventListener('click', async () => {
            const visible = commentSection.style.display !== 'none';
            commentSection.style.display = visible ? 'none' : 'block';
            if (!visible && commentList.innerHTML === '') {
                const r = await apiFetch(`/api/v1/feed/posts/${post.id}/comments/`);
                if (r && r.ok) {
                    const d = await r.json();
                    const items = Array.isArray(d) ? d : (d.results || []);
                    if (items.length === 0) {
                        commentList.innerHTML = '<p style="font-size:.85rem;color:var(--gray-400)">No comments yet.</p>';
                    } else {
                        commentList.innerHTML = items.map(c =>
                            `<div class="feed-comment-item">
                                <strong>${c.user_name || c.user?.email || 'User'}</strong>: ${c.content}
                             </div>`
                        ).join('');
                    }
                }
            }
        });

        // Comment submit
        const submitBtn    = card.querySelector('.comment-submit-btn');
        const commentInput = card.querySelector(`#dash-comment-input-${post.id}`);
        submitBtn.addEventListener('click', async () => {
            const content = commentInput.value.trim();
            if (!content) return;
            const r = await apiFetch(`/api/v1/feed/posts/${post.id}/comments/`, {
                method: 'POST',
                body: JSON.stringify({ content }),
            });
            if (r && r.ok) {
                commentInput.value = '';
                let me = {};
                try { me = JSON.parse(localStorage.getItem('current_user') || '{}'); } catch (_) {}
                commentList.innerHTML += `<div class="feed-comment-item"><strong>${me.email || 'You'}</strong>: ${content}</div>`;
            }
        });

        // Report
        card.querySelector('.report-btn').addEventListener('click', async () => {
            const reason = prompt('Report reason (spam / harassment / inappropriate / false_information):');
            if (!reason) return;
            const r = await apiFetch('/api/v1/feed/reports/', {
                method: 'POST',
                body: JSON.stringify({ post: post.id, reason }),
            });
            alert(r && r.ok ? 'Report submitted. Thank you.' : 'Could not submit report.');
        });

        return card;
    }

    // ── Load feed ─────────────────────────────────────────────────────────────
    const feedLoading = document.getElementById('dashboard-feed-loading');
    const feedEmpty   = document.getElementById('dashboard-feed-empty');
    const feedError   = document.getElementById('dashboard-feed-error');
    const feedList    = document.getElementById('dashboard-feed-list');
    const loadMoreBtn = document.getElementById('load-more-btn');

    let nextPage = '/api/v1/feed/posts/';

    async function loadFeedPage(url) {
        if (!url) return;
        const r = await apiFetch(url);
        if (!r) return;

        if (!r.ok) {
            feedLoading.style.display = 'none';
            feedError.style.display = 'block';
            return;
        }

        const data = await r.json();
        const posts = Array.isArray(data) ? data : (data.results || []);
        nextPage = (typeof data === 'object' && !Array.isArray(data)) ? data.next : null;

        feedLoading.style.display = 'none';

        if (posts.length === 0 && feedList.children.length === 0) {
            feedEmpty.style.display = 'block';
            return;
        }

        posts.forEach(post => feedList.appendChild(buildPostCard(post)));

        if (nextPage) {
            loadMoreBtn.style.display = 'block';
        } else {
            loadMoreBtn.style.display = 'none';
        }

        // Update "feed posts today" stat
        const today = new Date().toDateString();
        const todayCount = posts.filter(p => new Date(p.created_at).toDateString() === today).length;
        const statEl = document.getElementById('stat-posts');
        if (statEl) statEl.textContent = todayCount || '0';
    }

    loadMoreBtn.addEventListener('click', () => {
        if (nextPage) {
            loadMoreBtn.style.display = 'none';
            loadFeedPage(nextPage);
        }
    });

    // ── Load upcoming bookings sidebar ────────────────────────────────────────
    async function loadUpcomingBookings() {
        const container = document.getElementById('upcoming-bookings-list');
        if (!container) return;

        const r = await apiFetch('/api/v1/bookings/');
        if (!r || !r.ok) {
            container.innerHTML = '<p style="color:var(--gray-400);font-size:.875rem">Could not load bookings.</p>';
            return;
        }

        const data = await r.json();
        const bookings = Array.isArray(data) ? data : (data.results || []);

        const upcoming = bookings
            .filter(b => ['PENDING', 'CONFIRMED'].includes(b.status))
            .sort((a, b) => new Date(a.booking_date + 'T' + a.start_time) - new Date(b.booking_date + 'T' + b.start_time))
            .slice(0, 3);

        // Update stat
        const statEl = document.getElementById('stat-upcoming');
        if (statEl) statEl.textContent = upcoming.length;
        const completedStat = document.getElementById('stat-completed');
        if (completedStat) completedStat.textContent = bookings.filter(b => b.status === 'COMPLETED').length;

        if (upcoming.length === 0) {
            container.innerHTML = '<p style="color:var(--gray-400);font-size:.875rem;padding:.5rem 0">No upcoming bookings.</p>';
            return;
        }

        container.innerHTML = upcoming.map(b => {
            const trainerName = b.trainer_name || 'Trainer';
            const avatar = b.trainer_profile_photo
                || `https://ui-avatars.com/api/?name=${encodeURIComponent(trainerName)}&size=38&background=e5e7eb&color=374151`;
            const serviceName = b.service_name || 'Session';
            const trainerProfileId = b.trainer_profile_id || b.trainer;
            const trainerProfileLink = trainerProfileId
                ? `<a href="/clients/trainers/${trainerProfileId}/" aria-label="View ${trainerName}'s profile">`
                : '';
            const trainerProfileLinkEnd = trainerProfileId ? '</a>' : '';
            return `
                <div class="upcoming-item">
                    ${trainerProfileLink}<img src="${avatar}" alt="${trainerName}" style="width:38px;height:38px;border-radius:50%;object-fit:cover">${trainerProfileLinkEnd}
                    <div>
                        <div class="item-name">${trainerName}</div>
                        <div class="item-meta">${formatDate(b.booking_date)} · ${b.start_time?.slice(0,5) || ''}</div>
                    </div>
                    <span class="booking-type">${serviceName}</span>
                </div>`;
        }).join('');
    }

    // ── Load suggested trainers sidebar ───────────────────────────────────────
    async function loadSuggestedTrainers() {
        const container = document.getElementById('suggested-trainers-list');
        if (!container) return;

        const r = await apiFetch('/api/v1/trainers/');
        if (!r || !r.ok) {
            container.innerHTML = '<p style="color:var(--gray-400);font-size:.875rem">Could not load trainers.</p>';
            return;
        }

        const data = await r.json();
        const trainers = (Array.isArray(data) ? data : (data.results || [])).slice(0, 3);

        if (trainers.length === 0) {
            container.innerHTML = '<p style="color:var(--gray-400);font-size:.875rem;padding:.5rem 0">No trainers found.</p>';
            return;
        }

        container.innerHTML = trainers.map(t => {
            const name = t.name || t.email || 'Trainer';
            const avatar = t.profile_photo
                || `https://ui-avatars.com/api/?name=${encodeURIComponent(name)}&size=38&background=e5e7eb&color=374151`;
            const spec = (t.specializations || [])[0]?.name || t.specializations?.[0] || '';
            return `
                <div class="suggest-item">
                    <a href="/clients/trainers/${t.id}/" aria-label="View ${name}'s profile"><img src="${avatar}" alt="${name}" style="width:38px;height:38px;border-radius:50%;object-fit:cover"></a>
                    <div class="suggest-copy">
                        <div class="item-name"><a href="/clients/trainers/${t.id}/" style="text-decoration:none;color:inherit">${name}</a></div>
                        <div class="item-meta">${spec}</div>
                    </div>
                    <a href="/clients/book/${t.id}/" class="follow-button" style="text-decoration:none">Book</a>
                </div>`;
        }).join('');
    }

    async function loadTrainerServices() {
        const container = document.getElementById('trainer-services-list');
        if (!container) return;

        const response = await apiFetch('/api/v1/trainers/');
        if (!response || !response.ok) {
            container.innerHTML = '<p style="color:var(--gray-400);font-size:.875rem">Could not load services.</p>';
            return;
        }

        const data = await response.json();
        const trainers = Array.isArray(data) ? data : (data.results || []);
        const services = trainers.flatMap((trainer) =>
            (trainer.services || [])
                .filter((service) => service.is_active)
                .map((service) => ({ trainer, service }))
        ).slice(0, 6);

        container.replaceChildren();
        if (services.length === 0) {
            container.innerHTML = '<p style="color:var(--gray-400);font-size:.875rem;padding:.5rem 0">No trainer services available yet.</p>';
            return;
        }

        services.forEach(({ trainer, service }) => {
            const item = document.createElement('div');
            item.className = 'suggest-item';
            const copy = document.createElement('div');
            copy.className = 'suggest-copy';
            const serviceName = document.createElement('div');
            serviceName.className = 'item-name';
            serviceName.textContent = service.name;
            const trainerLine = document.createElement('div');
            trainerLine.className = 'item-meta';
            const trainerLink = document.createElement('a');
            trainerLink.href = `/clients/trainers/${trainer.id}/`;
            trainerLink.textContent = trainer.name || trainer.email || 'Trainer';
            trainerLink.style.cssText = 'color:inherit;text-decoration:none';
            trainerLine.appendChild(trainerLink);
            const details = document.createElement('div');
            details.className = 'item-meta';
            details.textContent = `$${service.price} · ${service.duration_minutes} min`;
            copy.append(serviceName, trainerLine, details);
            const bookLink = document.createElement('a');
            bookLink.href = `/clients/book/${trainer.id}/`;
            bookLink.className = 'follow-button';
            bookLink.textContent = 'Book';
            bookLink.style.textDecoration = 'none';
            item.append(copy, bookLink);
            container.appendChild(item);
        });
    }

    // ── Run all ───────────────────────────────────────────────────────────────
    await Promise.all([
        loadFeedPage(nextPage),
        loadUpcomingBookings(),
        loadSuggestedTrainers(),
        loadTrainerServices(),
    ]);
})();
