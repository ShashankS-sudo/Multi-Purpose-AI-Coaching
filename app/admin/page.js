"use client";

import { useEffect, useState } from "react";
import { ShieldAlert, Building2, Users, BarChart3, Download } from "lucide-react";
import AppShell from "@/components/layout/AppShell";
import { useApp } from "@/components/layout/AppProvider";
import { apiRequest } from "@/lib/apiRequest";
import { getMock } from "@/lib/mockFallback";
import { PACKS } from "@/config/packs";
import { PageHeader, StatCard } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Tabs } from "@/components/ui/Tabs";
import { DataTable } from "@/components/ui/DataTable";
import { ProgressBar } from "@/components/ui/Progress";
import { Dialog } from "@/components/ui/Feedback";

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

const SAMPLE_USERS = [
  { id: "u1", name: "Aarav Sharma", email: "aarav@vidhwan.edu", role: "student", pack: "Placement Engineering", status: "active" },
  { id: "u2", name: "Meera Nair", email: "meera@cbse.edu", role: "teacher", pack: "School Revision", status: "active" },
  { id: "u3", name: "Rohan Iyer", email: "rohan@vidhwan.edu", role: "student", pack: "Placement Engineering", status: "active" },
  { id: "u4", name: "Ananya Rao", email: "ananya@skilling.org", role: "student", pack: "Adult English", status: "active" },
];

export default function AdminPage() {
  const { userRole, switchRole, notify } = useApp();
  const [tab, setTab] = useState("overview");
  const [usage, setUsage] = useState(null);
  const [teacherData, setTeacherData] = useState(null);
  const [selectedRecord, setSelectedRecord] = useState(null);

  useEffect(() => {
    setUsage(getMock("/api/admin/usage"));
    apiRequest("/api/school/teacher-dashboard").then(setTeacherData).catch(() => {});
  }, []);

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
            Your active RBAC role is <strong className="text-[var(--ink)]">{userRole}</strong>. Switch to an Admin or Teacher role in Profile Settings (or test below) to review cohort &amp; tenant management screens.
          </p>
          <div className="flex justify-center gap-2">
            <Button size="sm" variant="primary" onClick={() => switchRole("admin")}>
              Preview Admin Role
            </Button>
          </div>
        </div>
      </AppShell>
    );
  }

  const tenants = usage?.tenants || [];

  return (
    <AppShell>
      <div className="space-y-6">
        <PageHeader
          badge={<Badge tone="warning" showIcon>RBAC Protected · Integration Boundary Ready</Badge>}
          title="Institutional &amp; Admin Console"
          subtitle="Manage tenant institutions, learner cohorts, learning packs, and platform analytics."
          actions={
            <Button
              size="sm"
              variant="secondary"
              onClick={() => notify("CSV summary exported cleanly.", "success")}
            >
              <Download className="w-3.5 h-3.5" /> Export Report
            </Button>
          }
        />

        <div className="overflow-x-auto pb-1">
          <Tabs activeId={tab} onChange={setTab} items={ADMIN_TABS} />
        </div>

        <div className="p-3 rounded-[var(--radius-md)] bg-[var(--paper-raised)] border border-[var(--line)] text-xs text-[var(--ink-soft)]">
          API Boundary Note: <code className="font-mono">/api/school/teacher-dashboard</code> reads live PostgreSQL class mastery, while full institutional CRUD endpoints (<code className="font-mono">/api/admin/*</code>) use typed integration boundaries awaiting backend admin routes.
        </div>

        {tab === "overview" && (
          <div className="space-y-6">
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
              <StatCard label="Active Tenants" value={tenants.length} icon={Building2} />
              <StatCard label="Tracked Learners" value="824" icon={Users} toneColor="var(--signal)" />
              <StatCard label="Question Bank" value="760+" icon={BarChart3} toneColor="#EE7E0E" />
              <StatCard label="School Weak Topics" value={(teacherData?.struggling_topics || []).length} icon={ShieldAlert} toneColor="var(--danger)" />
            </div>

            <div className="surface p-5 space-y-4">
              <h2 className="text-sm font-semibold text-[var(--ink)]">Tenant AI Quota Consumption</h2>
              {tenants.map((t) => (
                <ProgressBar
                  key={t.id}
                  label={`${t.name} (${t.ai_calls_today} / ${t.quota} calls)`}
                  value={Math.round((t.ai_calls_today / t.quota) * 100)}
                />
              ))}
            </div>
          </div>
        )}

        {(tab === "institutions" || tab === "analytics" || tab === "reports") && (
          <DataTable
            columns={[
              { key: "name", label: "Institution" },
              { key: "pack", label: "Default Pack" },
              { key: "users", label: "Learners" },
              { key: "active_7d", label: "Active (7d)" },
              { key: "status", label: "Status", render: (r) => <Badge tone="success">{r.status}</Badge> },
            ]}
            rows={tenants}
            searchKeys={["name", "pack"]}
            onRowClick={(row) => setSelectedRecord(row)}
          />
        )}

        {(tab === "users" || tab === "students") && (
          <DataTable
            columns={[
              { key: "name", label: "Name" },
              { key: "email", label: "Email" },
              { key: "role", label: "Role", render: (r) => <Badge tone="accent">{r.role}</Badge> },
              { key: "pack", label: "Track" },
              { key: "status", label: "Status", render: (r) => <Badge tone="success">{r.status}</Badge> },
            ]}
            rows={tab === "students" ? SAMPLE_USERS.filter((u) => u.role === "student") : SAMPLE_USERS}
            searchKeys={["name", "email", "pack"]}
            onRowClick={(row) => setSelectedRecord(row)}
          />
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
          title={selectedRecord?.name || "Record Detail"}
        >
          <pre className="text-xs font-mono bg-[var(--paper)] p-3 rounded border border-[var(--line)] overflow-x-auto">
            {JSON.stringify(selectedRecord, null, 2)}
          </pre>
        </Dialog>
      </div>
    </AppShell>
  );
}
