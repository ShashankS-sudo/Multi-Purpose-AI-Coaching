"use client";

import { useState } from "react";
import { UploadCloud, FileText, Download, Trash2 } from "lucide-react";
import AppShell from "@/components/layout/AppShell";
import PackBoundaryCard from "@/components/access/PackBoundaryCard";
import { useApp } from "@/components/layout/AppProvider";
import { isRouteSupportedForPack } from "@/config/packs";
import { apiRequest, resolveBackendUrl } from "@/lib/apiRequest";
import { PageHeader } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Textarea } from "@/components/ui/Input";
import { EmptyState, ConfirmationDialog } from "@/components/ui/Feedback";

export default function ResumePage() {
  const { activePack, notify } = useApp();
  const routeSupported = isRouteSupportedForPack(activePack.pack_id, "/resume");
  const [file, setFile] = useState(null);
  const [jd, setJd] = useState("");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);

  async function handleAnalyze(e) {
    e.preventDefault();
    if (!file) return;
    setLoading(true);
    try {
      const form = new FormData();
      form.append("file", file);
      form.append("job_description", jd);
      const res = await apiRequest("/api/resume/review", {
        method: "POST",
        allowMock: false,
        body: form,
        isForm: true,
      });
      setResult(res);
      notify("Resume analysis complete.", "success");
    } catch (err) {
      notify(err?.status === 401 ? "Sign in via OTP to upload and review resumes." : err?.message || "Resume review failed.", "error");
    } finally {
      setLoading(false);
    }
  }

  async function handleDelete() {
    if (!result?.document_id) {
      setResult(null);
      return;
    }
    await apiRequest(`/api/resume/${result.document_id}`, { method: "DELETE" }).catch(() => {});
    setResult(null);
    setFile(null);
    notify("Resume document deleted.", "info");
  }

  if (!routeSupported) {
    return (
      <AppShell>
        <PackBoundaryCard
          routePath="/resume"
          moduleTitle="Resume Intelligence & JD Match"
          description="ATS keyword extraction and technical resume review belong strictly to Placement Engineering."
        />
      </AppShell>
    );
  }

  return (
    <AppShell>
      <div className="space-y-6">
        <PageHeader
          badge={<Badge tone="accent">Placement ATS Tools</Badge>}
          title="Resume Intelligence &amp; JD Match"
          subtitle="Upload your PDF resume for structured skill extraction, gap analysis, and targeted improvements."
        />

        <div className="grid lg:grid-cols-12 gap-6">
          <form onSubmit={handleAnalyze} className="lg:col-span-5 surface p-5 space-y-4">
            <div>
              <label className="block text-xs font-medium text-[var(--ink)] mb-1.5">Resume PDF</label>
              <label className="flex flex-col items-center justify-center p-6 rounded-[var(--radius-md)] border border-dashed border-[var(--line)] bg-[var(--paper)] hover:border-[var(--accent)] cursor-pointer text-center transition-colors">
                <UploadCloud className="w-6 h-6 text-[var(--accent)] mb-2" />
                <span className="text-xs font-medium text-[var(--ink)]">
                  {file ? file.name : "Choose PDF resume file"}
                </span>
                <span className="text-[11px] text-[var(--ink-soft)] mt-0.5">PDF up to 5MB</span>
                <input
                  type="file"
                  accept="application/pdf,.pdf"
                  onChange={(e) => setFile(e.target.files?.[0] || null)}
                  className="hidden"
                />
              </label>
            </div>

            <Textarea
              id="resume-jd"
              rows={5}
              label="Target Job Description (Optional)"
              value={jd}
              onChange={(e) => setJd(e.target.value)}
              placeholder="Paste role responsibilities and required skills..."
            />

            <Button type="submit" variant="brand" disabled={!file} loading={loading} className="w-full">
              Analyze Resume
            </Button>
          </form>

          <div className="lg:col-span-7">
            {!result ? (
              <EmptyState
                icon={FileText}
                title="No resume analyzed yet"
                description="Upload a PDF on the left to extract verified skills, project bullets, and missing keywords."
              />
            ) : (
              <div className="surface p-6 space-y-5">
                <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-[var(--line)]">
                  <div>
                    <Badge tone="success" showIcon>Analyzed</Badge>
                    <h2 className="font-display text-lg font-bold text-[var(--ink)] mt-1">
                      ATS Breakdown
                    </h2>
                  </div>
                  <div className="flex gap-2">
                    {result.download_url && (
                      <a href={resolveBackendUrl(result.download_url)} target="_blank" rel="noreferrer">
                        <Button size="sm" variant="secondary">
                          <Download className="w-3.5 h-3.5" /> Download
                        </Button>
                      </a>
                    )}
                    <Button size="sm" variant="destructive" onClick={() => setConfirmDelete(true)}>
                      <Trash2 className="w-3.5 h-3.5" /> Delete
                    </Button>
                  </div>
                </div>

                {(() => {
                  const analysis = result?.analysis || result;
                  const ats = analysis?.ats_checks;
                  const fields = [
                    { key: "summary", label: "Summary" },
                    { key: "extracted_skills", label: "Extracted Skills" },
                    { key: "projects_detected", label: "Projects Detected" },
                    { key: "strengths", label: "Strengths" },
                    { key: "priority_fixes", label: "Priority Fixes" },
                    { key: "ats_warnings", label: "ATS Warnings" },
                  ];
                  return (
                    <div className="space-y-4">
                      {ats && (
                        <div className="grid sm:grid-cols-3 gap-2.5">
                          <div className="p-3 rounded-none bg-[var(--paper)] border border-[var(--line)] text-xs">
                            <div className="text-[var(--ink-soft)]">Length</div>
                            <div className="font-semibold text-[var(--ink)] tnum">
                              {ats.word_count ?? 0} words · {ats.page_count ?? 1} page(s)
                            </div>
                          </div>
                          <div className="p-3 rounded-none bg-[var(--paper)] border border-[var(--line)] text-xs">
                            <div className="text-[var(--ink-soft)]">Quantified Metrics</div>
                            <div className="font-semibold text-[var(--ink)] tnum">
                              {ats.quantified_metrics_count ?? 0} detected
                            </div>
                          </div>
                          <div className="p-3 rounded-none bg-[var(--paper)] border border-[var(--line)] text-xs">
                            <div className="text-[var(--ink-soft)]">JD Alignment</div>
                            <div className="font-semibold text-[var(--ink)] tnum">
                              {ats.jd_alignment_pct !== null && ats.jd_alignment_pct !== undefined
                                ? `${ats.jd_alignment_pct}%`
                                : "No JD provided"}
                            </div>
                          </div>
                        </div>
                      )}

                      {ats?.jd_missing_keywords?.length > 0 && (
                        <div className="space-y-1">
                          <div className="text-xs font-semibold uppercase tracking-wider text-[var(--ink-soft)]">
                            Missing JD Keywords
                          </div>
                          <div className="flex flex-wrap gap-1.5">
                            {ats.jd_missing_keywords.map((kw, idx) => (
                              <Badge key={idx} tone="warning">{kw}</Badge>
                            ))}
                          </div>
                        </div>
                      )}

                      {fields.map(({ key, label }) => {
                        const val = analysis?.[key] ?? result?.[key];
                        if (!val || (Array.isArray(val) && val.length === 0)) return null;
                        return (
                          <div key={key} className="space-y-1">
                            <div className="text-xs font-semibold uppercase tracking-wider text-[var(--ink-soft)]">
                              {label}
                            </div>
                            <div className="text-sm text-[var(--ink)]">
                              {Array.isArray(val) ? (
                                <div className="flex flex-wrap gap-1.5">
                                  {val.map((item, idx) => (
                                    <Badge key={idx} tone="neutral">{String(item)}</Badge>
                                  ))}
                                </div>
                              ) : (
                                String(val)
                              )}
                            </div>
                          </div>
                        );
                      })}

                      {Array.isArray(analysis?.bullet_rewrites) && analysis.bullet_rewrites.length > 0 && (
                        <div className="space-y-2">
                          <div className="text-xs font-semibold uppercase tracking-wider text-[var(--ink-soft)]">
                            Suggested Bullet Rewrites
                          </div>
                          {analysis.bullet_rewrites.map((bw, idx) => (
                            <div key={idx} className="p-3 rounded-none bg-[var(--paper)] border border-[var(--line)] text-xs space-y-1">
                              {bw.original && <div className="text-[var(--ink-soft)]">Before: {bw.original}</div>}
                              {bw.improved && <div className="text-[var(--signal)] font-medium">Improved: {bw.improved}</div>}
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  );
                })()}
              </div>
            )}
          </div>
        </div>

        <ConfirmationDialog
          open={confirmDelete}
          onClose={() => setConfirmDelete(false)}
          onConfirm={handleDelete}
          destructive
          title="Delete stored resume?"
          message="This removes your uploaded PDF and analysis record from the backend storage."
          confirmLabel="Delete permanently"
        />
      </div>
    </AppShell>
  );
}
