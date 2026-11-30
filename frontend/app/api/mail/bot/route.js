import { NextResponse } from "next/server";
import { dispatchAutomatedMail, getMailBotStatus } from "@/lib/mailBot";

export async function GET() {
  const status = await getMailBotStatus();
  return NextResponse.json(status);
}

export async function POST(request) {
  try {
    const { event = "login", to, name, otpCode = "482910" } = await request.json();
    if (!to || !String(to).includes("@")) {
      return NextResponse.json({ detail: "Valid recipient email 'to' is required." }, { status: 400 });
    }
    const res = await dispatchAutomatedMail({
      event,
      to: String(to).trim(),
      name: name || "Learner",
      otpCode: event === "welcome" ? "" : String(otpCode),
    });
    return NextResponse.json(res);
  } catch (err) {
    return NextResponse.json({ detail: err.message || "Mail bot dispatch failed" }, { status: 500 });
  }
}
