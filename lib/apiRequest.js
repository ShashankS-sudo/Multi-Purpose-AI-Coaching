// lib/apiRequest.js
// Unified multi-tenant API client with localStorage session/header injection,
// 20s GET response caching, strict HTTP validation forwarding, and clean offline fallbacks.

import { getMock } from "./mockFallback";

const DEFAULT_TENANT = "00000000-0000-0000-0000-000000000001";
const CACHE_TTL_MS = 20_000;

let getCache = new Map();

export function clearApiCache() {
  getCache = new Map();
}

export function resolveBackendUrl(path) {
  if (!path || typeof path !== "string") return path;
  if (/^https?:\/\//i.test(path)) return path;

  const publicBase =
    (typeof process !== "undefined" ? process.env.NEXT_PUBLIC_API_BASE : "")?.trim().replace(/\/+$/, "") || "";
  if (!publicBase) return path;

  // Keep Next.js server routes on same origin (they forward to BACKEND_API_BASE server-side & handle SMTP)
  if (path.startsWith("/api/auth/") || path.startsWith("/api/mail/")) {
    return path;
  }
  if (path.startsWith("/")) {
    return `${publicBase}${path}`;
  }
  return path;
}

function readLocal(key, fallback = null) {
  if (typeof window === "undefined") return fallback;
  try {
    const v = window.localStorage.getItem(key);
    return v === null ? fallback : v;
  } catch {
    return fallback;
  }
}

function readLocalJSON(key) {
  if (typeof window === "undefined") return null;
  try {
    const v = window.localStorage.getItem(key);
    return v ? JSON.parse(v) : null;
  } catch {
    return null;
  }
}

function buildHeaders(extra = {}) {
  const tenantId = readLocal("vidhwan_tenant_id", DEFAULT_TENANT);
  const token = readLocal("vidhwan_auth_token", null);
  const user = readLocalJSON("vidhwan_user");

  const headers = {
    "Content-Type": "application/json",
    "X-Tenant-ID": tenantId,
    ...extra,
  };
  if (token) headers["Authorization"] = `Bearer ${token}`;
  if (user?.user_id) headers["X-User-Id"] = user.user_id;
  if (user?.user_sha_key) headers["X-User-Sha-Key"] = user.user_sha_key;
  return headers;
}

const USE_MOCK_FALLBACK =
  typeof process !== "undefined" && process.env.NEXT_PUBLIC_USE_MOCK_FALLBACK === "true";

export async function apiRequest(endpoint, options = {}) {
  const {
    method = "GET",
    body,
    isForm = false,
    skipCache = false,
    allowMock = true,
  } = options;

  if (method === "GET" && !skipCache) {
    const cached = getCache.get(endpoint);
    if (cached && cached.expires > Date.now()) {
      return cached.data;
    }
  } else if (method !== "GET") {
    clearApiCache();
  }

  const fetchOpts = {
    method,
    headers: isForm ? buildHeaders({ "Content-Type": undefined }) : buildHeaders(),
  };
  if (isForm) {
    delete fetchOpts.headers["Content-Type"];
    fetchOpts.body = body;
  } else if (body !== undefined) {
    fetchOpts.body = JSON.stringify(body);
  }

  try {
    const res = await fetch(resolveBackendUrl(endpoint), fetchOpts);
    if (!res.ok) {
      const errJson = await res.json().catch(() => null);
      const msg = errJson?.detail || errJson?.message || res.statusText || "Request failed";
      const err = new Error(msg);
      err.status = res.status;
      err.isHttp = true;
      throw err;
    }
    const contentType = res.headers.get("content-type") || "";
    const data = contentType.includes("application/json")
      ? await res.json()
      : await res.text();

    if (method === "GET" && !skipCache) {
      getCache.set(endpoint, { expires: Date.now() + CACHE_TTL_MS, data });
    }
    return data;
  } catch (err) {
    const neverMock =
      allowMock === false ||
      endpoint.startsWith("/api/auth/") ||
      endpoint.startsWith("/api/coding/run") ||
      endpoint.startsWith("/api/resume/review") ||
      endpoint.startsWith("/api/tutor/");

    if (
      !neverMock &&
      USE_MOCK_FALLBACK &&
      (err?.status === undefined || err?.status >= 500 || err?.status === 404)
    ) {
      const mock = getMock(endpoint, options);
      if (mock !== undefined) return mock;
    }
    throw err;
  }
}

export function switchTenantCacheReset() {
  clearApiCache();
}
