// config/packs.js
// Single source of truth for Vidhwan learning packs, safety profiles, CS taxonomy,
// Sarvam AI Indian regional languages, and 36 Indian States/UTs mapping.

export const BRAND = {
  name: "Vidhwan",
  wordmark: "Vidhwan Labs",
  orange: "#EE7E0E",
  obsidian: "#0B0E14",
};

export const SAFETY_PROFILES = {
  adult_standard: {
    id: "adult_standard",
    label: "Standard Adult",
    requiresGuardianConsent: false,
    allowLeaderboards: true,
    allowOpenChat: true,
    piiRedactionLevel: "standard",
    streaksStyle: "optional",
    crisisDetectionEnabled: false,
  },
  "minor-safe": {
    id: "minor-safe",
    label: "Minor-Safe (DPDP Act 2023)",
    requiresGuardianConsent: true,
    allowLeaderboards: false,
    allowOpenChat: false,
    piiRedactionLevel: "strict",
    streaksStyle: "gentle",
    crisisDetectionEnabled: false,
  },
  adult_gentle: {
    id: "adult_gentle",
    label: "Gentle Adult",
    requiresGuardianConsent: false,
    allowLeaderboards: false,
    allowOpenChat: true,
    piiRedactionLevel: "standard",
    streaksStyle: "gentle",
    crisisDetectionEnabled: false,
  },
  sensitive: {
    id: "sensitive",
    label: "Sensitive Support",
    requiresGuardianConsent: false,
    allowLeaderboards: false,
    allowOpenChat: true,
    piiRedactionLevel: "strict",
    streaksStyle: "non_judgemental",
    crisisDetectionEnabled: true,
    crisisHelpline: { name: "Tele-MANAS", numbers: ["14416", "1800-891-4416"] },
  },
};

export const SARVAM_LANGUAGES = [
  { code: "en-IN", label: "English", nativeLabel: "English" },
  { code: "hi-IN", label: "Hindi", nativeLabel: "हिन्दी" },
  { code: "kn-IN", label: "Kannada", nativeLabel: "ಕನ್ನಡ" },
  { code: "ta-IN", label: "Tamil", nativeLabel: "தமிழ்" },
  { code: "te-IN", label: "Telugu", nativeLabel: "తెలుగు" },
  { code: "ml-IN", label: "Malayalam", nativeLabel: "മലയാളം" },
  { code: "mr-IN", label: "Marathi", nativeLabel: "मराठी" },
  { code: "bn-IN", label: "Bengali", nativeLabel: "বাংলা" },
  { code: "gu-IN", label: "Gujarati", nativeLabel: "ગુજરાતી" },
  { code: "pa-IN", label: "Punjabi", nativeLabel: "ਪੰਜਾਬੀ" },
  { code: "od-IN", label: "Odia", nativeLabel: "ଓଡ଼ିଆ" },
];

export const INDIAN_STATES = [
  "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh", "Goa",
  "Gujarat", "Haryana", "Himachal Pradesh", "Jharkhand", "Karnataka", "Kerala",
  "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya", "Mizoram", "Nagaland",
  "Odisha", "Punjab", "Rajasthan", "Sikkim", "Tamil Nadu", "Telangana", "Tripura",
  "Uttar Pradesh", "Uttarakhand", "West Bengal",
  "Andaman and Nicobar Islands", "Chandigarh",
  "Dadra and Nagar Haveli and Daman and Diu", "Delhi", "Jammu and Kashmir",
  "Ladakh", "Lakshadweep", "Puducherry",
];

export const STATE_DEFAULT_LANG = {
  "Andhra Pradesh": "te-IN",
  "Arunachal Pradesh": "hi-IN",
  "Assam": "bn-IN",
  "Bihar": "hi-IN",
  "Chhattisgarh": "hi-IN",
  "Goa": "mr-IN",
  "Gujarat": "gu-IN",
  "Haryana": "hi-IN",
  "Himachal Pradesh": "hi-IN",
  "Jharkhand": "hi-IN",
  "Karnataka": "kn-IN",
  "Kerala": "ml-IN",
  "Madhya Pradesh": "hi-IN",
  "Maharashtra": "mr-IN",
  "Manipur": "hi-IN",
  "Meghalaya": "en-IN",
  "Mizoram": "en-IN",
  "Nagaland": "en-IN",
  "Odisha": "od-IN",
  "Punjab": "pa-IN",
  "Rajasthan": "hi-IN",
  "Sikkim": "hi-IN",
  "Tamil Nadu": "ta-IN",
  "Telangana": "te-IN",
  "Tripura": "bn-IN",
  "Uttar Pradesh": "hi-IN",
  "Uttarakhand": "hi-IN",
  "West Bengal": "bn-IN",
  "Andaman and Nicobar Islands": "hi-IN",
  "Chandigarh": "pa-IN",
  "Dadra and Nagar Haveli and Daman and Diu": "gu-IN",
  "Delhi": "hi-IN",
  "Jammu and Kashmir": "hi-IN",
  "Ladakh": "hi-IN",
  "Lakshadweep": "ml-IN",
  "Puducherry": "ta-IN",
};

export function getStateDefaultLanguage(state) {
  return STATE_DEFAULT_LANG[state] || "hi-IN";
}

export const PACKS = {
  placement_engineering: {
    pack_id: "placement_engineering",
    version: "2.0.0",
    status: "active",
    display_name: "Placement Engineering",
    short_description: "Aptitude, 400 CS fundamentals across 8 subjects, isolated coding runner, mock interviews, and ATS resume intelligence.",
    audience: "engineering_students",
    audience_label: "Engineering Student",
    safety_profile: "adult_standard",
    accent_color: "#2876B9",
    accent_soft: "#E5EFF8",
    badge_text: "Placement",
    languages: ["en-IN", "hi-IN", "kn-IN"],
    goal_types: [
      { id: "placement_ready", label: "Get placement-ready" },
      { id: "interview_prep", label: "Crack technical interviews" },
      { id: "coding_fluency", label: "Build coding fluency" },
    ],
    taxonomy: {
      cs_fundamentals: [
        { id: "cs_dsa", label: "Data Structures & Algorithms", count: 50 },
        { id: "cs_daa", label: "Design & Analysis of Algorithms", count: 50 },
        { id: "cs_oop", label: "Object-Oriented Programming", count: 50 },
        { id: "cs_cn", label: "Computer Networks", count: 50 },
        { id: "cs_os", label: "Operating Systems", count: 50 },
        { id: "cs_dbms", label: "Database Management Systems", count: 50 },
        { id: "cs_se_sd", label: "System Design & Software Eng.", count: 50 },
        { id: "cs_coa", label: "COA & Compilers", count: 50 },
      ],
    },
    activities: ["quiz", "code", "ai_conversation", "file_review"],
    scoring: {
      method: "weighted_readiness",
      score_range: "0-100",
      min_attempts_confidence: 5,
      weights: { aptitude: 0.25, cs_fundamentals: 0.35, coding: 0.25, interview: 0.15 },
      explanation: "Readiness combines aptitude accuracy, CS fundamentals mastery, sandbox coding passes, and interview rubric scores.",
    },
    plan_templates: [
      { id: "t15", minutes: 15, label: "Quick sharpen (15m)" },
      { id: "t30", minutes: 30, label: "Focused sprint (30m)" },
      { id: "t60", minutes: 60, label: "Deep work (60m)" },
      { id: "t120", minutes: 120, label: "Placement marathon (120m)" },
    ],
    ai_limits_per_day: { ai_conversation: 20, explain: 40, hint: 30 },
    labels: {
      score_name: "Readiness Score",
      coach_name: "Placement Coordinator",
      learner_name: "Student",
      cohort_example: "Final-Year CSE",
    },
  },

  school_revision: {
    pack_id: "school_revision",
    version: "2.0.0",
    status: "active",
    display_name: "School Revision",
    short_description: "CBSE Class 9–10 Mathematics revision with 60 verified questions, 12 lessons, and a strictly scoped minor-safe AI tutor.",
    audience: "school_students",
    audience_label: "School Student",
    safety_profile: "minor-safe",
    accent_color: "#159C87",
    accent_soft: "#E1F3F0",
    badge_text: "School",
    languages: ["en-IN", "hi-IN", "kn-IN"],
    goal_types: [
      { id: "exam_prep", label: "Board exam readiness (Class 10)" },
      { id: "daily_revision", label: "Consistent daily Maths revision" },
    ],
    taxonomy: {
      maths: [
        { id: "algebra", label: "Real Numbers, Polynomials & Quadratics" },
        { id: "geometry", label: "Triangles & Coordinate Geometry" },
        { id: "trigonometry", label: "Introduction & Applications of Trigonometry" },
        { id: "mensuration", label: "Circles, Surface Areas & Statistics" },
      ],
    },
    activities: ["quiz", "lesson", "ai_conversation"],
    scoring: {
      method: "topic_mastery",
      levels: ["Needs practice", "Getting there", "Confident", "Mastered"],
      min_attempts_confidence: 5,
      explanation: "Syllabus Mastery tracks steady topic understanding with no public student leaderboards or peer comparisons.",
    },
    plan_templates: [
      { id: "t15", minutes: 15, label: "Quick revise (15m)" },
      { id: "t30", minutes: 30, label: "Daily school block (30m)" },
      { id: "t45", minutes: 45, label: "Chapter deep dive (45m)" },
    ],
    ai_limits_per_day: { ai_conversation: 10, explain: 25 },
    labels: {
      score_name: "Syllabus Mastery",
      coach_name: "Subject Teacher",
      learner_name: "Student",
      cohort_example: "Class 10-A CBSE",
    },
  },

  adult_english: {
    pack_id: "adult_english",
    version: "2.0.0",
    status: "active",
    display_name: "Adult English",
    short_description: "Practical workplace and everyday English powered by Sarvam AI across 11 Indian languages, with gentle non-punitive feedback.",
    audience: "adult_learners",
    audience_label: "Adult Learner",
    safety_profile: "adult_gentle",
    accent_color: "#4A6FA0",
    accent_soft: "#EAEFF5",
    badge_text: "English",
    languages: ["en-IN", "hi-IN", "kn-IN", "ta-IN", "te-IN", "ml-IN", "mr-IN", "bn-IN", "gu-IN", "pa-IN", "od-IN"],
    goal_types: [
      { id: "workplace_english", label: "Speak clearly at work" },
      { id: "everyday_english", label: "Everyday & travel English" },
    ],
    taxonomy: {
      speaking: [
        { id: "greetings", label: "Greetings & Introductions" },
        { id: "workplace", label: "Workplace & Customer Calls" },
        { id: "banking", label: "Banking, Healthcare & Services" },
        { id: "travel", label: "Travel & Public Situations" },
      ],
    },
    activities: ["lesson", "speaking", "ai_conversation", "quiz"],
    scoring: {
      method: "level_progress",
      levels: ["Beginner (A1)", "Elementary (A2)", "Intermediate (B1)", "Confident (B2)"],
      min_attempts_confidence: 5,
      explanation: "Fluency Level grows with steady practice and regional-bridge drills; missed days never reduce your level.",
    },
    plan_templates: [
      { id: "t10", minutes: 10, label: "Daily warm-up (10m)" },
      { id: "t20", minutes: 20, label: "Guided conversation (20m)" },
      { id: "t30", minutes: 30, label: "Speaking + vocab (30m)" },
    ],
    ai_limits_per_day: { ai_conversation: 15, tts: 40, stt: 40 },
    labels: {
      score_name: "Fluency Level",
      coach_name: "Language Mentor",
      learner_name: "Learner",
      cohort_example: "Regional Bridge Batch",
    },
  },

  wellbeing_habits: {
    pack_id: "wellbeing_habits",
    version: "0.1.0-guardrail",
    status: "design_guardrail_only",
    display_name: "Wellbeing & Habits",
    short_description: "Non-punitive habit reflection guardrail blueprint with Tele-MANAS escalation (not an independent runnable pack).",
    audience: "general",
    audience_label: "Member",
    safety_profile: "sensitive",
    accent_color: "#5FA8A0",
    accent_soft: "#E6F2F0",
    badge_text: "Guardrail",
    languages: ["en-IN"],
    goal_types: [],
    taxonomy: {},
    activities: [],
    scoring: {
      method: "non_scored_reflection",
      explanation: "Design consideration for non-punitive feedback and crisis-detection escalation boundaries.",
    },
    plan_templates: [],
    ai_limits_per_day: {},
    labels: {
      score_name: "Reflection",
      coach_name: "Wellbeing Advisor",
      learner_name: "Member",
      cohort_example: "Reference Profile",
    },
  },
};

export const RUNNABLE_PACKS = Object.values(PACKS).filter(
  (p) => p.status !== "design_guardrail_only"
);

export function getPack(packId) {
  return PACKS[packId] || PACKS.placement_engineering;
}

export function getSafety(packId) {
  const pack = getPack(packId);
  return SAFETY_PROFILES[pack.safety_profile] || SAFETY_PROFILES.adult_standard;
}

export const TENANTS = {
  "00000000-0000-0000-0000-000000000001": {
    id: "00000000-0000-0000-0000-000000000001",
    name: "Vidhwan Engineering Campus",
    default_pack: "placement_engineering",
  },
  tenant_school_cbse: {
    id: "tenant_school_cbse",
    name: "Vidhwan CBSE Academy",
    default_pack: "school_revision",
  },
  tenant_ngo_english: {
    id: "tenant_ngo_english",
    name: "Regional Skilling Center",
    default_pack: "adult_english",
  },
};
