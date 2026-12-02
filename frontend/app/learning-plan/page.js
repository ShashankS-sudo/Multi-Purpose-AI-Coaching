"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { CheckCircle2, Circle, Clock, ArrowRight } from "lucide-react";
import AppShell from "@/components/layout/AppShell";
import { useApp } from "@/components/layout/AppProvider";
import { apiRequest } from "@/lib/apiRequest";
import { PageHeader } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { ProgressBar } from "@/components/ui/Progress";
import { LoadingSkeleton, EmptyState } from "@/components/ui/Feedback";
import { Button } from "@/components/ui/Button";

export default function LearningPlanPage() {
  const { activePack, isAuthenticated, notify } = useApp();
  const [minutes, setMinutes] = useState(activePack.plan_templates?.[0]?.minutes || 30);
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setMinutes(activePack.plan_templates?.[0]?.minutes || 30);
  }, [activePack.pack_id, activePack.plan_templates]);

  useEffect(() => {
    if (!isAuthenticated) return;
    let active = true;
    setLoading(true);

    if (activePack.pack_id === "adult_english") {
      apiRequest("/api/english/overview", { skipCache: true })
        .then((res) => {
          if (!active) return;
          const lessons = res?.lessons || [];
          const targetCount = Math.max(1, Math.min(lessons.length || 3, Math.round(minutes / 10)));
          const list = lessons.slice(0, targetCount).map((les, idx) => ({
            id: les.id || `eng_plan_${idx}`,
            title: les.title || (les.node_id || `English Lesson ${idx + 1}`).replace(/_/g, " "),
            type: "english_lesson",
            minutes: les.duration_min || 10,
            reason: "Everyday & workplace English micro-lesson",
            status: "pending",
          }));
          if (list.length === 0) {
            list.push({
              id: "eng_bridge_daily",
              title: "Regional Bridge & Spoken Clarity Drill",
              type: "speaking",
              minutes: Math.min(15, minutes),
              reason: "Practise polite everyday phrases in English, Hindi, or Kannada",
              status: "pending",
            });
          }
          setItems(list);
        })
        .catch(() => {
          if (active) setItems([]);
        })
        .finally(() => active && setLoading(false));
      return () => {
        active = false;
      };
    }

    const endpoint =
      activePack.pack_id === "school_revision"
        ? `/api/school/plan?minutes_per_day=${minutes}`
        : `/api/plan/today?daily_minutes=${minutes}`;

    apiRequest(endpoint, { skipCache: true })
      .then((res) => {
        if (!active) return;
        const list = (res?.items || []).map((it, idx) => ({
          id: it.id || it.item_id || `plan_${idx}`,
          title:
            it.title ||
            `${(it.activity_type || it.activity || "Study Session").replace(/_/g, " ")}${
              it.node_id ? ` (${it.node_id})` : ""
            }`,
          type: it.type || it.activity_type || it.chapter || "module",
          minutes: it.estimated_minutes || it.minutes || 15,
          reason: it.reason || "Recommended from recorded mastery gaps",
          status: it.status || "pending",
        }));
        setItems(list);
      })
      .catch(() => {
        if (active) setItems([]);
      })
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [activePack.pack_id, minutes, isAuthenticated]);

  async function toggle(id, nextStatus) {
    setItems((prev) => prev.map((it) => (it.id === id ? { ...it, status: nextStatus } : it)));
    if (activePack.pack_id === "placement_engineering") {
      await apiRequest(`/api/plan/item/${encodeURIComponent(id)}/status`, {
        method: "POST",
        body: { status: nextStatus },
      }).catch(() => {});
    }
    notify(`Updated step to ${nextStatus}.`, "success");
  }

  const doneCount = items.filter((i) => i.status === "completed").length;
  const pct = items.length ? Math.round((doneCount / items.length) * 100) : 0;

  return (
    <AppShell>
      <div className="space-y-6">
        <PageHeader
          badge={<Badge tone="accent">{activePack.display_name}</Badge>}
          title="Learning Plan & Roadmap"
          subtitle="Adjust daily time capacity to fit your schedule without falling behind."
          actions={
            <div className="flex flex-wrap gap-1.5">
              {(activePack.plan_templates || []).map((tpl) => (
                <button
                  key={tpl.id}
                  type="button"
                  onClick={() => setMinutes(tpl.minutes)}
                  className={`px-3 py-1.5 rounded-[var(--radius-sm)] text-xs font-medium border cursor-pointer ${
                    minutes === tpl.minutes
                      ? "bg-[var(--accent)] text-white border-[var(--accent)]"
                      : "bg-[var(--paper-raised)] text-[var(--ink-soft)] border-[var(--line)]"
                  }`}
                >
                  {tpl.label}
                </button>
              ))}
            </div>
          }
        />

        <div className="surface p-5">
          <ProgressBar
            label={`Daily Goal Completion (${doneCount}/${items.length} modules)`}
            value={pct}
            color={activePack.accent_color}
          />
        </div>

        {loading ? (
          <LoadingSkeleton rows={4} />
        ) : items.length === 0 ? (
          <EmptyState
            title="No scheduled modules yet"
            description="Complete a diagnostic or practice question to generate your personalized roadmap."
            action={
              <Link href={activePack.pack_id === "placement_engineering" ? "/aptitude" : "/practice"}>
                <Button variant="brand" size="sm">Start Practice <ArrowRight className="w-3.5 h-3.5" /></Button>
              </Link>
            }
          />
        ) : (
          <div className="surface divide-y divide-[var(--line)]">
            {items.map((item) => {
              const done = item.status === "completed";
              return (
                <div key={item.id} className="p-4 sm:p-5 flex flex-wrap items-center justify-between gap-4">
                  <div className="flex items-start gap-3">
                    <button
                      type="button"
                      onClick={() => toggle(item.id, done ? "pending" : "completed")}
                      className="mt-0.5 text-[var(--ink-soft)] hover:text-[var(--signal)] cursor-pointer"
                    >
                      {done ? <CheckCircle2 className="w-5 h-5 text-[var(--signal)]" /> : <Circle className="w-5 h-5" />}
                    </button>
                    <div>
                      <div className={`text-sm font-semibold capitalize ${done ? "line-through text-[var(--ink-soft)]" : "text-[var(--ink)]"}`}>
                        {item.title}
                      </div>
                      <p className="text-xs text-[var(--ink-soft)] mt-0.5">{item.reason}</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2.5">
                    <span className="inline-flex items-center gap-1 text-xs text-[var(--ink-soft)]">
                      <Clock className="w-3.5 h-3.5" /> {item.minutes}m
                    </span>
                    <Badge tone={done ? "success" : "neutral"}>{item.status}</Badge>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </AppShell>
  );
}
