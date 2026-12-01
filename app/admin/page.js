"use client";

import { useEffect, useState } from "react";
import { ShieldAlert, Building2, Users, BarChart3, Download } from "lucide-react";
import AppShell from "@/components/layout/AppShell";
import { useApp } from "@/components/layout/AppProvider";
import { apiRequest } from "@/lib/apiRequest";
import { PACKS } from "@/config/packs";
import { PageHeader, StatCard } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Tabs } from "@/components/ui/Tabs";
import { DataTable } from "@/components/ui/DataTable";
import { Dialog, EmptyState } from "@/components/ui/Feedback";

const ADMIN_TABS = [
  { id: "overview", label: "Overview" },
  { id: "institutions", label: "Institutions" },
  { id: "users", label: "Users" },
  { id: "students", label: "Students" },
  { id: "packs", label: "Learning Packs" },
  { id: "content", label: "Content" },
  { id: "assessments", label: "Assessments" },
  { id: "analytics", label: "Analytics" },
  { id: "reports", label: "Reports" },
  { id: "settings", label: "Settings" },
];

export default function AdminPage() {
  const { userRole, switchRole, isAuthenticated, notify } = useApp();
  const [tab, setTab] = useState("overview");
  const [liveUsage, setLiveUsage] = useState(null);
  const [teacherData, setTeacherData] = useState(null);
  const [selectedRecord, setSelectedRecord] = useState(null);

  useEffect(() => {
    if (!isAuthenticated) {
      setLiveUsage(null);
      setTeacherData(null);
      return;
    }
    apiRequest("/api/school/teacher-dashboard", { skipCache: true })
      .then(setTeacherData)
      .catch(() => setTeacherData(null));
    apiRequest("/api/admin/usage", { allowMock: false, skipCache: true })
      .then(setLiveUsage)
      .catch(() => setLiveUsage(null));
  }, [isAuthenticated]);

  async function handleExportReport() {
    if (!isAuthenticated) {
      notify("Sign in as a coach or admin to export cohort CSV reports.", "error");
      return;
    }
    try {
      const csvText = await apiRequest("/api/coach/export.csv", {
        allowMock: false,
        skipCache: true,
      });
      const blob = new Blob([typeof csvText === "string" ? csvText : JSON.stringify(csvText)], {
        type: "text/csv;charset=utf-8",
      });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "cohort_readiness_report.csv";
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      notify("Cohort CSV report downloaded.", "success");
    } catch (err) {
      notify(err?.message || "CSV export requires coach/admin privileges.", "error");
    }
  }

  const authorized = userRole === "admin" || userRole === "teacher";

  if (!authorized) {
    return (
      <AppShell>
        <div className="surface p-8 max-w-lg mx-auto my-8 text-center space-y-4">
          <div className="w-11 h-11 rounded-full bg-[var(--danger-soft)] text-[var(--danger)] flex items-center justify-center mx-auto">
            <ShieldAlert className="w-5 h-5" />
          </div>
          <h1 className="font-display text-xl font-bold text-[var(--ink)]">
            Admin &amp; Institutional Access Restricted
          </h1>
          <p className="text-xs text-[var(--ink-soft)] leading-relaxed">
            Your active RBAC role is <strong className="text-[var(--ink)]">{userRole}</strong>. Switch to an Admin or Teacher role in Profile Settings to inspect cohort and school telemetry.
          </p>
          <div className="flex justify-center gap-2">
            <Button size="sm" variant="primary" onClick={() => switchRole("admin")}>
              Switch to Admin Role
            </Button>
          </div>
        </div>
      </AppShell>
    );
  }

  const topicAverages = teacherData?.topic_averages || [];
  const learnersNeedingSupport = teacherData?.learners_needing_support || [];
  const schoolLearners = topicAverages.reduce((max, t) => Math.max(max, Number(t.learners_count || 0)), 0);

  return (
    <AppShell>
      <div className="space-y-6">
        <PageHeader
          badge={<Badge tone="warning" showIcon>RBAC Protected · Live API Only</Badge>}
          title="Institutional &amp; Admin Console"
          subtitle="Monitor live school telemetry, AI gateway usage, and configured Vidwan learning packs."
          actions={
            <Button size="sm" variant="secondary" onClick={handleExportReport}>
              <Download className="w-3.5 h-3.5" /> Export Report
            </Button>
          }
        />

        <div className="overflow-x-auto pb-1">
          <Tabs activeId={tab} onChange={setTab} items={ADMIN_TABS} />
        </div>

        <div className="p-3 rounded-none bg-[var(--paper-raised)] border border-[var(--line)] text-xs text-[var(--ink-soft)]">
          {liveUsage ? (
            <>
              Live PostgreSQL Governance Active: <strong className="text-[var(--ink)]">{liveUsage.tenant?.name}</strong> · Budget status:{" "}
              <strong className="text-[var(--ink)]">{liveUsage.budget?.alert_status}</strong>
            </>
          ) : (
            <>
              Backend Integration Status: <code className="font-mono">/api/school/teacher-dashboard</code> is live; sign in as a tenant admin for live{" "}
              <code className="font-mono">/api/admin/usage</code> and <code className="font-mono">/api/coach/export.csv</code> telemetry.
            </>
          )}
        </div>

        {tab === "overview" && (
          <div className="space-y-6">
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
              <StatCard label="Configured Packs" value={Object.keys(PACKS).length} icon={Building2} />
              <StatCard label="School Learners" value={schoolLearners} icon={Users} toneColor="var(--signal)" />
              <StatCard label="Learners Needing Support" value={learnersNeedingSupport.length} icon={ShieldAlert} toneColor="var(--danger)" />
              <StatCard label="Curriculum Items" value="760+" icon={BarChart3} toneColor="var(--accent)" />
            </div>

            {liveUsage?.ai_summary && (
              <div className="surface p-5 space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h2 className="text-sm font-semibold text-[var(--ink)]">Live AI Gateway Usage ({liveUsage.tenant?.name})</h2>
                  <Badge tone="success">Live DB Telemetry</Badge>
                </div>
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                  <div className="p-3 rounded-none bg-[var(--paper)] border border-[var(--line)]">
                    <div className="text-[var(--ink-soft)]">Total AI Calls</div>
                    <div className="text-base font-bold text-[var(--ink)] tnum">{liveUsage.ai_summary.total_calls}</div>
                  </div>
                  <div className="p-3 rounded-none bg-[var(--paper)] border border-[var(--line)]">
                    <div className="text-[var(--ink-soft)]">Cache Hit Rate</div>
                    <div className="text-base font-bold text-[var(--signal)] tnum">{liveUsage.ai_summary.cache_hit_rate_pct}%</div>
                  </div>
                  <div className="p-3 rounded-none bg-[var(--paper)] border border-[var(--line)]">
                    <div className="text-[var(--ink-soft)]">Avg Latency</div>
                    <div className="text-base font-bold text-[var(--ink)] tnum">{liveUsage.ai_summary.avg_latency_ms} ms</div>
                  </div>
                  <div className="p-3 rounded-none bg-[var(--paper)] border border-[var(--line)]">
                    <div className="text-[var(--ink-soft)]">Fallbacks / Errors</div>
                    <div className="text-base font-bold text-[var(--ink)] tnum">{liveUsage.ai_summary.fallback_or_error_calls}</div>
                  </div>
                </div>
                {(liveUsage.by_feature || []).length > 0 && (
                  <div className="grid sm:grid-cols-2 gap-2">
                    {liveUsage.by_feature.map((f) => (
                      <div key={f.feature} className="p-2.5 rounded-none bg-[var(--paper)] border border-[var(--line)] text-xs flex justify-between">
                        <span className="font-mono text-[var(--ink)]">{f.feature}</span>
                        <span className="text-[var(--ink-soft)] tnum">{f.calls} calls · {f.avg_latency_ms}ms</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}

            <div className="surface p-5 space-y-4">
              <h2 className="text-sm font-semibold text-[var(--ink)]">Live School Mastery Gaps (/api/school/teacher-dashboard)</h2>
              {topicAverages.length === 0 ? (
                <EmptyState
                  title="No school telemetry loaded"
                  description="Sign in and submit CBSE revision attempts to populate live PostgreSQL topic averages."
                />
              ) : (
                <DataTable
                  columns={[
                    { key: "topic_name", label: "Topic" },
                    { key: "average_mastery", label: "Average Mastery" },
                    { key: "learners_count", label: "Learners" },
                  ]}
                  rows={topicAverages}
                  searchKeys={["topic_name", "node_id"]}
                  onRowClick={(row) => setSelectedRecord(row)}
                />
              )}
            </div>
          </div>
        )}

        {(tab === "institutions" || tab === "users" || tab === "students" || tab === "analytics" || tab === "reports") && (
          <div className="surface p-6">
            <EmptyState
              title="Backend /api/admin/* endpoint not connected"
              description="No mock user or institution rows are displayed. Add institutional CRUD endpoints in FastAPI to populate this live table."
            />
          </div>
        )}

        {(tab === "packs" || tab === "content" || tab === "assessments" || tab === "settings") && (
          <div className="grid md:grid-cols-2 gap-4">
            {Object.values(PACKS).map((p) => (
              <div key={p.pack_id} className="surface p-5 space-y-2" style={{ borderLeft: `4px solid ${p.accent_color}` }}>
                <div className="flex justify-between items-center">
                  <span className="font-semibold text-sm text-[var(--ink)]">{p.display_name}</span>
                  <Badge tone="neutral">{p.safety_profile}</Badge>
                </div>
                <p className="text-xs text-[var(--ink-soft)]">{p.short_description}</p>
              </div>
            ))}
          </div>
        )}

        <Dialog
          open={Boolean(selectedRecord)}
          onClose={() => setSelectedRecord(null)}
          title={selectedRecord?.topic_name || "Record Detail"}
        >
          <pre className="text-xs font-mono bg-[var(--paper)] p-3 rounded border border-[var(--line)] overflow-x-auto">
            {JSON.stringify(selectedRecord, null, 2)}
          </pre>
        </Dialog>
      </div>
    </AppShell>
  );
}
