"use client";

import { useEffect, useState } from "react";
import { ShieldAlert, Building2, Users, BarChart3 } from "lucide-react";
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
  const { userRole, switchRole, isAuthenticated } = useApp();
  const [tab, setTab] = useState("overview");
  const [teacherData, setTeacherData] = useState(null);
  const [selectedRecord, setSelectedRecord] = useState(null);

  useEffect(() => {
    if (!isAuthenticated) return;
    apiRequest("/api/school/teacher-dashboard", { skipCache: true })
      .then(setTeacherData)
      .catch(() => setTeacherData(null));
  }, [isAuthenticated]);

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

  const strugglingTopics = teacherData?.struggling_topics || [];
  const totalStudents = teacherData?.student_count ?? 0;

  return (
    <AppShell>
      <div className="space-y-6">
        <PageHeader
          badge={<Badge tone="warning" showIcon>RBAC Protected · Live API Only</Badge>}
          title="Institutional &amp; Admin Console"
          subtitle="Monitor live school telemetry and manage configured Vidhwan learning packs."
        />

        <div className="overflow-x-auto pb-1">
          <Tabs activeId={tab} onChange={setTab} items={ADMIN_TABS} />
        </div>

        <div className="p-3 rounded-[var(--radius-md)] bg-[var(--paper-raised)] border border-[var(--line)] text-xs text-[var(--ink-soft)]">
          Backend Integration Status: <code className="font-mono">/api/school/teacher-dashboard</code> is live; institutional tenant &amp; user directory routes (<code className="font-mono">/api/admin/*</code>) are not yet configured in the FastAPI backend.
        </div>

        {tab === "overview" && (
          <div className="space-y-6">
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
              <StatCard label="Configured Packs" value={Object.keys(PACKS).length} icon={Building2} />
              <StatCard label="School Learners" value={totalStudents} icon={Users} toneColor="var(--signal)" />
              <StatCard label="Struggling Topics" value={strugglingTopics.length} icon={ShieldAlert} toneColor="var(--danger)" />
              <StatCard label="Curriculum Items" value="760+" icon={BarChart3} toneColor="var(--accent)" />
            </div>

            <div className="surface p-5 space-y-4">
              <h2 className="text-sm font-semibold text-[var(--ink)]">Live School Mastery Gaps (/api/school/teacher-dashboard)</h2>
              {strugglingTopics.length === 0 ? (
                <EmptyState
                  title="No struggling topics reported"
                  description="School class mastery gaps from PostgreSQL will appear here as learners submit CBSE revision attempts."
                />
              ) : (
                <DataTable
                  columns={[
                    { key: "topic_name", label: "Topic" },
                    { key: "avg_mastery", label: "Average Mastery" },
                    { key: "attempts", label: "Attempts" },
                  ]}
                  rows={strugglingTopics}
                  searchKeys={["topic_name"]}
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
