// lib/apiRequest.js
// Unified multi-tenant API client with localStorage session/header injection,
// 20s GET response caching, strict HTTP validation forwarding, cloud/ngrok URL resolution,
// and safe error normalization.

const DEFAULT_TENANT = "00000000-0000-0000-0000-000000000001";
const CACHE_TTL_MS = 20_000;

let getCache = new Map();
let pendingPrefSync = null;

export function clearApiCache() {
  getCache = new Map();
}

export function registerPendingPrefSync(promise) {
  if (!promise) return;
  const wrapped = Promise.resolve(promise).finally(() => {
    if (pendingPrefSync === wrapped) pendingPrefSync = null;
  });
  pendingPrefSync = wrapped;
}

export function formatApiError(errPayload, fallbackText = "Request failed") {
  if (!errPayload) return fallbackText;
  if (typeof errPayload === "string") return errPayload;

  const detail = errPayload.detail ?? errPayload.message ?? errPayload.error;
  if (typeof detail === "string" && detail.trim()) return detail.trim();

  if (Array.isArray(detail)) {
    const msgs = detail
      .map((item) => {
        if (typeof item === "string") return item;
        if (item && typeof item === "object") {
          return item.msg || item.message || item.detail || "";
        }
        return "";
      })
      .filter(Boolean);
    if (msgs.length > 0) return msgs.join("; ");
  }

  if (detail && typeof detail === "object") {
    const nested = detail.message || detail.msg || detail.error;
    if (typeof nested === "string" && nested.trim()) return nested.trim();
  }

  return fallbackText;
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

export async function apiRequest(endpoint, options = {}) {
  const {
    method = "GET",
    body,
    isForm = false,
    skipCache = false,
    bypassSyncWait = false,
  } = options;

  if (!bypassSyncWait && pendingPrefSync && !endpoint.startsWith("/api/auth/preferences")) {
    await pendingPrefSync;
  }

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

  const res = await fetch(resolveBackendUrl(endpoint), fetchOpts);
  if (!res.ok) {
    const errJson = await res.json().catch(() => null);
    const msg = formatApiError(errJson, res.statusText || "Request failed");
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
}

export function switchTenantCacheReset() {
  clearApiCache();
}
