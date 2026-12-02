"use client";

import { useState } from "react";
import { MarketingNav, MarketingFooter } from "@/components/layout/MarketingChrome";
import { Input, Select, Textarea } from "@/components/ui/Input";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import { useApp } from "@/components/layout/AppProvider";

export default function ContactPage() {
  const { notify } = useApp();
  const [form, setForm] = useState({ name: "", email: "", topic: "Institutional Onboarding", message: "" });
  const [sent, setSent] = useState(false);

  function handleSubmit(e) {
    e.preventDefault();
    setSent(true);
    notify("Inquiry captured locally (connect backend /api/contact endpoint for persistence).", "info");
  }

  return (
    <div className="min-h-screen flex flex-col bg-[var(--paper)]">
      <MarketingNav />
      <main className="flex-1 max-w-3xl w-full mx-auto px-4 sm:px-6 py-12 space-y-6">
        <div>
          <Badge tone="brand" className="mb-2">Contact Vidhwan Labs</Badge>
          <h1 className="font-display text-3xl font-bold text-[var(--ink)]">Start a conversation</h1>
          <p className="text-sm text-[var(--ink-soft)] mt-1">
            Questions about institutional cohorts, CBSE deployments, or custom learning packs? Send an inquiry below.
          </p>
        </div>

        <div className="surface p-6 sm:p-8">
          {sent ? (
            <div className="space-y-3">
              <Badge tone="success" showIcon>Enquiry recorded (Frontend Boundary)</Badge>
              <p className="text-sm text-[var(--ink-soft)]">
                Thank you, {form.name}. Note: persistent CRM delivery requires wiring <code className="font-mono text-xs">POST /api/contact</code> on the FastAPI backend.
              </p>
              <Button variant="secondary" size="sm" onClick={() => setSent(false)}>
                Send another message
              </Button>
            </div>
          ) : (
            <form onSubmit={handleSubmit} className="space-y-4">
              <div className="grid sm:grid-cols-2 gap-4">
                <Input
                  id="c-name"
                  label="Full Name"
                  required
                  value={form.name}
                  onChange={(e) => setForm({ ...form, name: e.target.value })}
                />
                <Input
                  id="c-email"
                  type="email"
                  label="Work or Institution Email"
                  required
                  value={form.email}
                  onChange={(e) => setForm({ ...form, email: e.target.value })}
                />
              </div>
              <Select
                id="c-topic"
                label="Inquiry Category"
                value={form.topic}
                onChange={(e) => setForm({ ...form, topic: e.target.value })}
              >
                <option value="Institutional Onboarding">Institutional Onboarding</option>
                <option value="School Revision Deployment">School Revision Deployment</option>
                <option value="Adult English & Sarvam AI">Adult English &amp; Sarvam AI</option>
                <option value="Technical Support">Technical Support</option>
              </Select>
              <Textarea
                id="c-msg"
                rows={4}
                label="Message"
                required
                value={form.message}
                onChange={(e) => setForm({ ...form, message: e.target.value })}
                placeholder="Tell us about your learner cohort or requirements..."
              />
              <Button type="submit" variant="brand">Submit Inquiry</Button>
            </form>
          )}
        </div>
      </main>
      <MarketingFooter />
    </div>
  );
}
