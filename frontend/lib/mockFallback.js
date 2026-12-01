// lib/mockFallback.js
// Graceful offline fallback + clear boundaries for unimplemented backend modules
// (e.g. full Admin RBAC CRUD routes beyond /api/school/teacher-dashboard).

const MOCKS = {
  "/api/dashboard/readiness": {
    readiness_score: 68,
    active_days_7d: 4,
    confidence: "moderate",
    explanation: "Sample readiness snapshot (sign in to sync live PostgreSQL metrics).",
    node_mastery: {
      cs_dsa: { mastery: 74, attempts: 18, confidence: "high" },
      cs_os: { mastery: 56, attempts: 12, confidence: "medium" },
      cs_dbms: { mastery: 78, attempts: 16, confidence: "high" },
      cs_cn: { mastery: 62, attempts: 9, confidence: "low" },
      aptitude_quant: { mastery: 71, attempts: 21, confidence: "high" },
      coding_arrays: { mastery: 66, attempts: 8, confidence: "medium" },
    },
  },
  "/api/plan/today": {
    items: [
      { id: "p1", activity_type: "cs_quiz", node_id: "cs_os", estimated_minutes: 20, reason: "Strengthen process scheduling", status: "pending" },
      { id: "p2", activity_type: "coding_practice", node_id: "coding_arrays", estimated_minutes: 25, reason: "Two-pointer drills", status: "pending" },
      { id: "p3", activity_type: "interview_mock", node_id: "cs_dbms", estimated_minutes: 15, reason: "ACID & indexing fluency", status: "completed" },
    ],
  },
  "/api/admin/usage": {
    _boundaryNotice: "Admin API routes (/api/admin/*) are stubbed at the frontend integration boundary.",
    tenants: [
      { id: "00000000-0000-0000-0000-000000000001", name: "Vidhwan Engineering Campus", pack: "Placement Engineering", users: 412, active_7d: 318, ai_calls_today: 412, quota: 1000, status: "active" },
      { id: "tenant_school_cbse", name: "Vidhwan CBSE Academy", pack: "School Revision", users: 248, active_7d: 194, ai_calls_today: 185, quota: 600, status: "active" },
      { id: "tenant_ngo_english", name: "Regional Skilling Center", pack: "Adult English", users: 164, active_7d: 121, ai_calls_today: 146, quota: 500, status: "active" },
    ],
  },
};

export function getMock(endpoint, options = {}) {
  const base = endpoint.split("?")[0];
  if (base in MOCKS) return MOCKS[base];
  if (options?.method && options.method !== "GET" && !endpoint.startsWith("/api/auth/")) {
    return { ok: true, mocked: true };
  }
  return undefined;
}
