"""P1-D Resume Review Service: PDF Validation, Private Signed Storage, ATS Extraction & AI Critique."""
from __future__ import annotations

import hashlib
import hmac
import io
import os
import re
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from psycopg.types.json import Jsonb
from pypdf import PdfReader

from services.ai_gateway import DEFAULT_TENANT_ID, run_ai_json
from services.db import get_db_connection

BACKEND_DIR = Path(__file__).resolve().parent.parent
PRIVATE_UPLOADS_DIR = BACKEND_DIR / "private_uploads"
MAX_RESUME_BYTES = 5 * 1024 * 1024  # 5 MB

RESUME_REVIEW_SKILL = """
You are an expert Campus Placement Resume Coach reviewing an engineering student's resume.
Strictly ground every observation ONLY in the extracted resume text and optional Job Description (JD).
NEVER invent companies, projects, certifications, or metrics that do not appear in the resume text.
Return ONLY valid JSON matching this exact schema:
{
  "extracted_skills": ["<skills explicitly found in the resume>"],
  "projects_detected": ["<short titles/summaries of projects present in the resume>"],
  "strengths": ["<2-4 concise resume strengths>"],
  "priority_fixes": ["<3-5 specific actionable fixes>"],
  "bullet_rewrites": [
    {"original": "<weak bullet or phrase from resume>", "improved": "<stronger action-verb rewrite using [X%] placeholders if metrics missing>"}
  ],
  "ats_warnings": ["<formatting, length, or missing section warnings>"],
  "summary": "<2-sentence placement readiness summary>"
}
""".strip()

TECH_KEYWORDS = {
    "python", "java", "c++", "c", "javascript", "typescript", "react", "next.js", "nextjs", "node",
    "fastapi", "django", "flask", "spring", "sql", "postgresql", "mysql", "mongodb", "redis",
    "docker", "kubernetes", "aws", "gcp", "azure", "git", "linux", "rest", "graphql",
    "machine learning", "deep learning", "nlp", "pandas", "numpy", "pytorch", "tensorflow",
    "html", "css", "tailwind", "dsa", "system design", "microservices", "ci/cd", "testing",
}

ACTION_VERBS = {
    "built", "designed", "implemented", "developed", "architected", "optimized", "reduced",
    "improved", "automated", "engineered", "deployed", "integrated", "led", "created", "launched",
}


def _sign_secret() -> bytes:
    return (os.getenv("AUTH_SHA_SECRET") or "vidhwan-resume-dev-secret").encode("utf-8")


def generate_signed_download_token(document_id: str, user_id: str, ttl_seconds: int = 300) -> tuple[str, int]:
    exp = int(time.time()) + ttl_seconds
    msg = f"{document_id}:{user_id}:{exp}".encode("utf-8")
    sig = hmac.new(_sign_secret(), msg, hashlib.sha256).hexdigest()
    return f"{exp}.{sig}", exp


def verify_signed_download_token(document_id: str, user_id: str, token: str) -> bool:
    try:
        exp_str, sig = token.split(".", 1)
        exp = int(exp_str)
        if time.time() > exp:
            return False
        expected = hmac.new(_sign_secret(), f"{document_id}:{user_id}:{exp}".encode("utf-8"), hashlib.sha256).hexdigest()
        return hmac.compare_digest(sig, expected)
    except Exception:
        return False


def extract_pdf_text(pdf_bytes: bytes) -> tuple[str, int]:
    """Validate %PDF header and extract clean text page-by-page with pypdf."""
    if not pdf_bytes.startswith(b"%PDF-"):
        raise ValueError("Invalid file: only genuine PDF documents are accepted.")
    if len(pdf_bytes) > MAX_RESUME_BYTES:
        raise ValueError("Resume PDF exceeds 5 MB size limit.")

    reader = PdfReader(io.BytesIO(pdf_bytes))
    pages_text: list[str] = []
    for page in reader.pages:
        txt = page.extract_text() or ""
        if txt.strip():
            pages_text.append(txt.strip())

    full_text = "\n\n".join(pages_text).strip()
    if len(full_text) < 80:
        raise ValueError(
            "Could not extract readable text from this PDF (it may be an image-only scan). "
            "Please export a text-selectable PDF resume."
        )
    return full_text, len(reader.pages)


def deterministic_ats_scan(resume_text: str, page_count: int, job_description: str = "") -> dict[str, Any]:
    """Fast, repeatable ATS + section + JD keyword gap check."""
    low = resume_text.lower()
    words = resume_text.split()
    expected_sections = {
        "education": any(k in low for k in ("education", "b.tech", "b.e", "bachelor", "university", "college", "cgpa", "gpa")),
        "skills": any(k in low for k in ("skills", "technologies", "tech stack", "languages")),
        "projects": any(k in low for k in ("project", "projects")),
        "experience_or_internships": any(k in low for k in ("experience", "internship", "intern", "employment")),
    }
    missing_sections = [sec for sec, present in expected_sections.items() if not present]
    quantified_hits = re.findall(r"\b\d+(?:\.\d+)?%|\b\d{2,}\+?(?:\s*(?:users|requests|ms|x|students|records))?\b", low)
    verbs_used = sorted(v for v in ACTION_VERBS if re.search(rf"\b{re.escape(v)}\b", low))
    skills_found = sorted(k for k in TECH_KEYWORDS if re.search(rf"(?<![a-z0-9]){re.escape(k)}(?![a-z0-9])", low))

    jd_matched: list[str] = []
    jd_missing: list[str] = []
    jd_alignment_pct: float | None = None
    if job_description.strip():
        jd_low = job_description.lower()
        jd_reqs = sorted(k for k in TECH_KEYWORDS if re.search(rf"(?<![a-z0-9]){re.escape(k)}(?![a-z0-9])", jd_low))
        if jd_reqs:
            jd_matched = [k for k in jd_reqs if k in skills_found]
            jd_missing = [k for k in jd_reqs if k not in skills_found]
            jd_alignment_pct = round((len(jd_matched) / len(jd_reqs)) * 100.0, 1)

    return {
        "page_count": page_count,
        "word_count": len(words),
        "sections_present": expected_sections,
        "missing_sections": missing_sections,
        "quantified_metrics_count": len(quantified_hits),
        "action_verbs_found": verbs_used[:10],
        "skills_found_deterministic": skills_found,
        "jd_alignment_pct": jd_alignment_pct,
        "jd_matched_keywords": jd_matched,
        "jd_missing_keywords": jd_missing,
    }


def upload_and_review_resume(
    *,
    filename: str,
    pdf_bytes: bytes,
    user_id: str,
    tenant_id: str = DEFAULT_TENANT_ID,
    job_description: str = "",
) -> dict[str, Any]:
    resume_text, page_count = extract_pdf_text(pdf_bytes)
    ats = deterministic_ats_scan(resume_text, page_count, job_description)

    PRIVATE_UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    doc_id = str(uuid.uuid4())
    safe_rel_path = f"private_uploads/{doc_id}.pdf"
    disk_path = BACKEND_DIR / safe_rel_path
    disk_path.write_bytes(pdf_bytes)
    expires_at = datetime.now(timezone.utc) + timedelta(days=30)

    def _validate(data: dict[str, Any]) -> dict[str, Any]:
        return {
            "extracted_skills": [str(x) for x in (data.get("extracted_skills") or ats["skills_found_deterministic"])][:20],
            "projects_detected": [str(x) for x in (data.get("projects_detected") or [])][:10],
            "strengths": [str(x) for x in (data.get("strengths") or [])][:6],
            "priority_fixes": [str(x) for x in (data.get("priority_fixes") or [])][:6],
            "bullet_rewrites": list(data.get("bullet_rewrites") or [])[:4],
            "ats_warnings": [str(x) for x in (data.get("ats_warnings") or [])][:6],
            "summary": str(data.get("summary") or "Resume analyzed against placement standards."),
        }

    def _fallback(_err: str) -> dict[str, Any]:
        warnings = []
        if ats["page_count"] > 2:
            warnings.append(f"Resume is {ats['page_count']} pages; target 1 page (max 2) for entry-level roles.")
        if ats["missing_sections"]:
            warnings.append(f"Missing sections detected: {', '.join(ats['missing_sections'])}.")
        if ats["quantified_metrics_count"] < 2:
            warnings.append("Few quantified metrics found; add concrete numbers (latency %, users served, test pass rate).")
        fixes = list(warnings) or ["Tailor project bullet points with clear Problem -> Action -> Measurable Outcome framing."]
        if ats["jd_missing_keywords"]:
            fixes.append(f"Missing keywords from target JD (add only if you genuinely know them): {', '.join(ats['jd_missing_keywords'][:8])}.")
        return {
            "extracted_skills": ats["skills_found_deterministic"],
            "projects_detected": [],
            "strengths": [
                f"Detected {len(ats['skills_found_deterministic'])} recognized technical keywords.",
                f"Document length: {ats['page_count']} page(s), {ats['word_count']} words.",
            ],
            "priority_fixes": fixes,
            "bullet_rewrites": [],
            "ats_warnings": warnings,
            "summary": (
                f"ATS scan completed ({ats['word_count']} words, {len(ats['skills_found_deterministic'])} skills found"
                + (f", {ats['jd_alignment_pct']}% JD keyword match" if ats["jd_alignment_pct"] is not None else "")
                + ")."
            ),
        }

    text_hash = hashlib.sha256(f"{resume_text}:{job_description}".encode("utf-8")).hexdigest()[:32]
    ai_feedback = run_ai_json(
        feature="resume_review",
        task="resume_analysis",
        prompt_version="v1",
        skill_prompt=RESUME_REVIEW_SKILL,
        user_prompt=(
            f"Filename: {filename}\nATS Summary: {ats}\n"
            f"Optional Target Job Description:\n{job_description.strip()[:1500] or '(none provided)'}\n\n"
            f"Extracted Resume Text:\n{resume_text[:4500]}"
        ),
        validator_fn=_validate,
        fallback_fn=_fallback,
        tenant_id=tenant_id,
        user_id=user_id,
        cache_payload={"text_hash": text_hash},
        untrusted_inputs=[resume_text, job_description],
    )

    combined_analysis = {**ai_feedback, "ats_checks": ats, "original_filename": filename}
    model_used = (ai_feedback.get("_meta") or {}).get("model", "deterministic")

    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO documents (id, tenant_id, user_id, storage_path, file_type, file_size_bytes, expires_at)
            VALUES (%s::uuid, %s::uuid, %s::uuid, %s, 'application/pdf', %s, %s);
            """,
            (doc_id, tenant_id, user_id, safe_rel_path, len(pdf_bytes), expires_at),
        )
        review_id = str(uuid.uuid4())
        cur.execute(
            """
            INSERT INTO document_reviews (id, document_id, tenant_id, analysis_json, optional_job_description, model)
            VALUES (%s::uuid, %s::uuid, %s::uuid, %s, %s, %s);
            """,
            (review_id, doc_id, tenant_id, Jsonb(combined_analysis), job_description.strip() or None, model_used),
        )
        conn.commit()

    token, exp_ts = generate_signed_download_token(doc_id, user_id)
    return {
        "document_id": doc_id,
        "review_id": review_id,
        "download_url": f"/api/resume/{doc_id}/download?token={token}&user_id={user_id}",
        "download_expires_at": exp_ts,
        "analysis": combined_analysis,
    }


def delete_resume_document(*, document_id: str, user_id: str, tenant_id: str) -> dict[str, Any]:
    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT storage_path FROM documents
            WHERE id = %s::uuid AND user_id = %s::uuid AND tenant_id = %s::uuid AND deleted_at IS NULL;
            """,
            (document_id, user_id, tenant_id),
        )
        row = cur.fetchone()
        if not row:
            raise ValueError("Resume document not found or already deleted.")
        rel_path = row[0]
        cur.execute(
            "UPDATE documents SET deleted_at = NOW() WHERE id = %s::uuid;",
            (document_id,),
        )
        conn.commit()

    target = BACKEND_DIR / rel_path
    if target.is_file():
        target.unlink()
    return {"document_id": document_id, "deleted": True}
