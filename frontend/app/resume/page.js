"use client";

import { useState } from "react";
import { UploadCloud, FileText, Download, Trash2 } from "lucide-react";
import AppShell from "@/components/layout/AppShell";
import { useApp } from "@/components/layout/AppProvider";
import { apiRequest } from "@/lib/apiRequest";
import { PageHeader } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Textarea } from "@/components/ui/Input";
import { EmptyState, ConfirmationDialog } from "@/components/ui/Feedback";

export default function ResumePage() {
  const { notify } = useApp();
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
                      <a href={result.download_url} target="_blank" rel="noreferrer">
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

                {["skills", "projects", "education", "gaps", "suggestions"].map((key) => {
                  const val = result[key] ?? result?.parsed?.[key];
                  if (!val) return null;
                  return (
                    <div key={key} className="space-y-1">
                      <div className="text-xs font-semibold uppercase tracking-wider text-[var(--ink-soft)]">
                        {key}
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
