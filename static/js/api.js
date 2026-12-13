/**
 * api.js — Shared authenticated fetch helper for Fittner.
 *
 * Usage:
 *   import { apiFetch, gymApiFetch, adminApiFetch } from '/static/js/api.js';
 *   const data = await apiFetch('/api/v1/clients/profile/');
 *
 * Handles:
 *  - Attaching Authorization header
 *  - Automatic token refresh on 401
 *  - Redirecting to respective login if refresh fails
 */

const ACCESS_KEY = 'access_token';
const REFRESH_KEY = 'refresh_token';
const USER_KEY = 'current_user';
const STORES = [localStorage, sessionStorage];
let refreshPromise = null;

export function getStorage() {
    for (const store of STORES) {
        if (store.getItem(ACCESS_KEY)) return store;
    }
    return null;
}

export function getToken(key = ACCESS_KEY) {
    for (const store of STORES) {
        const v = store.getItem(key);
        if (v) return v;
    }
    return null;
}

export function clearAuth() {
    for (const store of STORES) {
        store.removeItem(ACCESS_KEY);
        store.removeItem(REFRESH_KEY);
        store.removeItem(USER_KEY);
    }
}

export function getCurrentUser() {
    const raw = getToken(USER_KEY);
    if (!raw) return null;
    try { return JSON.parse(raw); } catch { return null; }
}

async function refreshTokens() {
    if (refreshPromise) return refreshPromise;

    refreshPromise = (async () => {
    const refresh = getToken(REFRESH_KEY);
    if (!refresh) return null;

    const res = await fetch('/api/v1/auth/token/refresh/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ refresh }),
    });

    if (!res.ok) return null;

    const data = await res.json();
    if (!data.access) return null;

    const store = getStorage() || localStorage;
    store.setItem(ACCESS_KEY, data.access);
    if (data.refresh) store.setItem(REFRESH_KEY, data.refresh);
    return data.access;
    })();

    try {
        return await refreshPromise;
    } finally {
        refreshPromise = null;
    }
}

function isAccessTokenNearExpiry(token) {
    try {
        const payload = token.split('.')[1]
            .replace(/-/g, '+')
            .replace(/_/g, '/');
        const claims = JSON.parse(atob(payload.padEnd(Math.ceil(payload.length / 4) * 4, '=')));
        return Number(claims.exp) * 1000 <= Date.now() + 30000;
    } catch {
        return false;
    }
}

async function getValidAccessToken(loginPath) {
    let access = getToken(ACCESS_KEY);
    if (!access) {
        window.location.replace(loginPath);
        return null;
    }

    if (isAccessTokenNearExpiry(access)) {
        access = await refreshTokens();
        if (!access) {
            clearAuth();
            window.location.replace(loginPath);
            return null;
        }
    }

    return access;
}

/**
 * apiFetch — drop-in replacement for fetch() with auth + auto-refresh for clients.
 */
export async function apiFetch(url, options = {}) {
    let access = await getValidAccessToken('/client/login/');
    if (!access) return;

    const makeHeaders = (token) => ({
        'Content-Type': 'application/json',
        ...options.headers,
        'Authorization': `Bearer ${token}`,
    });

    let res = await fetch(url, { ...options, headers: makeHeaders(access) });

    if (res.status === 401) {
        access = await refreshTokens();
        if (!access) {
            clearAuth();
            window.location.replace('/client/login/');
            return;
        }
        res = await fetch(url, { ...options, headers: makeHeaders(access) });
    }

    return res;
}

/**
 * trainerApiFetch — same as apiFetch but redirects to trainer login.
 */
export async function trainerApiFetch(url, options = {}) {
    let access = await getValidAccessToken('/trainer/login/');
    if (!access) return;

    const makeHeaders = (token) => ({
        'Content-Type': 'application/json',
        ...options.headers,
        'Authorization': `Bearer ${token}`,
    });

    let res = await fetch(url, { ...options, headers: makeHeaders(access) });

    if (res.status === 401) {
        access = await refreshTokens();
        if (!access) {
            clearAuth();
            window.location.replace('/trainer/login/');
            return;
        }
        res = await fetch(url, { ...options, headers: makeHeaders(access) });
    }

    return res;
}

/**
 * gymApiFetch — same as apiFetch but redirects to gym login.
 */
export async function gymApiFetch(url, options = {}) {
    let access = await getValidAccessToken('/gym/login/');
    if (!access) return;

    const makeHeaders = (token) => ({
        'Content-Type': 'application/json',
        ...options.headers,
        'Authorization': `Bearer ${token}`,
    });

    let res = await fetch(url, { ...options, headers: makeHeaders(access) });

    if (res.status === 401) {
        access = await refreshTokens();
        if (!access) {
            clearAuth();
            window.location.replace('/gym/login/');
            return;
        }
        res = await fetch(url, { ...options, headers: makeHeaders(access) });
    }

    return res;
}

/**
 * adminApiFetch — same as apiFetch but redirects to admin login.
 */
export async function adminApiFetch(url, options = {}) {
    let access = await getValidAccessToken('/admin-portal/login/');
    if (!access) return;

    const makeHeaders = (token) => ({
        'Content-Type': 'application/json',
        ...options.headers,
        'Authorization': `Bearer ${token}`,
    });

    let res = await fetch(url, { ...options, headers: makeHeaders(access) });

    if (res.status === 401) {
        access = await refreshTokens();
        if (!access) {
            clearAuth();
            window.location.replace('/admin-portal/login/');
            return;
        }
        res = await fetch(url, { ...options, headers: makeHeaders(access) });
    }

    return res;
}
