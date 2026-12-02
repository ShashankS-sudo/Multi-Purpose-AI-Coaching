// lib/coachNormalize.js
// Defensive normalizer for AI Coach responses. Never coerces raw objects via String(obj).

export function extractSafeText(value) {
  if (value === null || value === undefined) return "";
  if (typeof value === "string") return value.trim();
  if (typeof value === "number" || typeof value === "boolean") return String(value);
  if (Array.isArray(value)) {
    return value.map(extractSafeText).filter(Boolean).join(" ").trim();
  }
  if (typeof value === "object") {
    for (const key of ["answer", "reply", "text", "content", "message", "summary", "explanation"]) {
      if (key in value) {
        const extracted = extractSafeText(value[key]);
        if (extracted) return extracted;
      }
    }
  }
  return "";
}

export function normalizeCoachResponse(raw, fallbackPackId = "placement_engineering") {
  const safeDefault = {
    session_id: null,
    pack_id: fallbackPackId,
    status: "error",
    answer: "I could not read a valid response from the AI Coach. Please try asking again.",
    explanation: "",
    steps: [],
    sources: [],
    meta: { grounded: false, evidence_level: "unverified" },
  };

  if (raw === null || raw === undefined) return safeDefault;

  if (typeof raw === "string") {
    const trimmed = raw.trim();
    if (!trimmed) return safeDefault;
    if (trimmed.startsWith("{")) {
      try {
        return normalizeCoachResponse(JSON.parse(trimmed), fallbackPackId);
      } catch {
        // Plain text starting with '{' is treated below cleanly
      }
    }
    return {
      ...safeDefault,
      status: "answered",
      answer: trimmed,
    };
  }

  if (typeof raw !== "object" || Array.isArray(raw)) {
    return safeDefault;
  }

  const answer =
    extractSafeText(raw.answer) ||
    extractSafeText(raw.reply) ||
    extractSafeText(raw.ai_reply) ||
    extractSafeText(raw.text) ||
    extractSafeText(raw.message);

  const explanation = extractSafeText(raw.explanation);

  const rawSteps = Array.isArray(raw.steps) ? raw.steps : [];
  const steps = rawSteps.map(extractSafeText).filter(Boolean);

  const rawSources = Array.isArray(raw.sources) ? raw.sources : [];
  const sources = rawSources
    .filter((s) => s && typeof s === "object")
    .map((s) => ({
      type: extractSafeText(s.type) || "curriculum",
      id: extractSafeText(s.id),
      title: extractSafeText(s.title),
      topic: extractSafeText(s.topic),
    }))
    .filter((s) => Boolean(s.title));

  if (!answer && !explanation && steps.length === 0) {
    return safeDefault;
  }

  return {
    session_id: typeof raw.session_id === "string" ? raw.session_id : null,
    pack_id: typeof raw.pack_id === "string" ? raw.pack_id : fallbackPackId,
    status: typeof raw.status === "string" && raw.status.trim() ? raw.status.trim() : "answered",
    answer: answer || explanation || steps[0],
    explanation: answer && explanation !== answer ? explanation : "",
    steps,
    sources,
    meta: raw.meta && typeof raw.meta === "object" ? raw.meta : { grounded: sources.length > 0 },
  };
}
