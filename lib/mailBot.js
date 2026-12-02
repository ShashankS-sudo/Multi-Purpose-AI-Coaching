import nodemailer from "nodemailer";

const MAIL_LOG_BUFFER = [];
const MAX_LOGS = 25;

let cachedPool = null;
let cachedPoolSig = "";

function escapeHtml(raw) {
  return String(raw || "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function getSmtpConfig() {
  const user = process.env.SMTP_USER?.trim() || "";
  const pass = process.env.SMTP_PASS?.trim() || "";
  const host = process.env.SMTP_HOST?.trim() || "smtp.gmail.com";
  const port = Number(process.env.SMTP_PORT || 587);
  const from = process.env.SMTP_FROM?.trim() || `"Vidhwan AI Coaching" <${user || "noreply@vidhwanlabs.local"}>`;
  return { user, pass, host, port, from, configured: Boolean(user && pass) };
}

function getPooledTransporter(cfg) {
  const sig = `${cfg.host}:${cfg.port}:${cfg.user}`;
  if (!cachedPool || cachedPoolSig !== sig) {
    cachedPool = nodemailer.createTransport({
      pool: true,
      maxConnections: 5,
      maxMessages: 100,
      host: cfg.host,
      port: cfg.port,
      secure: cfg.port === 465,
      auth: { user: cfg.user, pass: cfg.pass },
    });
    cachedPoolSig = sig;
  }
  return cachedPool;
}

function buildPersonalizedTemplate({ event, name, otpCode }) {
  const safeName = escapeHtml(name || "Learner");
  const plainName = String(name || "Learner").trim() || "Learner";

  const copy = {
    login: {
      subject: `Thanks for signing in, ${plainName} — Your Vidhwan OTP (${otpCode})`,
      headline: `Thanks for trying to sign in, ${safeName}!`,
      intro:
        "We received a sign-in request for your Vidhwan AI Coaching account. Enter the one-time verification code below to continue safely:",
      plainIntro: `Hi ${plainName}, thanks for trying to sign in to Vidhwan AI Coaching. Your OTP code is: ${otpCode} (valid for 10 minutes).`,
    },
    register: {
      subject: `Welcome to Vidhwan Coaching, ${plainName} — Verify Your Account (${otpCode})`,
      headline: `Welcome, ${safeName}! Let's activate your account`,
      intro:
        "Thank you for creating your account on Vidhwan AI Coaching. Use this one-time verification code to verify your email and unlock your Placement & English workspace:",
      plainIntro: `Hi ${plainName}, welcome to Vidhwan AI Coaching! Your account verification OTP is: ${otpCode} (valid for 10 minutes).`,
    },
    resend: {
      subject: `Your refreshed Vidhwan OTP, ${plainName} (${otpCode})`,
      headline: `Here is your new verification code, ${safeName}`,
      intro:
        "You requested a fresh verification code. Enter the OTP below within 10 minutes to complete verification:",
      plainIntro: `Hi ${plainName}, here is your refreshed Vidhwan OTP code: ${otpCode} (valid for 10 minutes).`,
    },
    welcome: {
      subject: `You're all set, ${plainName}! Welcome to Vidhwan AI Coaching`,
      headline: `Account verified — welcome aboard, ${safeName}!`,
      intro:
        "Your account is now active and secured with SHA-256 user-key verification. You have full access to Aptitude (300), CS Fundamentals (200), Coding Sandbox & Socratic Coach, Mock Interviews, and Resume Review.",
      plainIntro: `Hi ${plainName}, your Vidhwan AI Coaching account is now verified and active!`,
    },
  };

  const spec = copy[event] || copy.register;
  const otpBlock = otpCode
    ? `<div style="font-size: 28px; font-weight: bold; letter-spacing: 6px; padding: 14px; background: #eef2ff; color: #1e1b4b; text-align: center; border-radius: 8px; margin: 18px 0;">
        ${escapeHtml(otpCode)}
      </div>
      <p style="font-size: 13px; color: #475569;">This code expires in <strong>10 minutes</strong>. Do not share it with anyone.</p>`
    : `<div style="padding: 12px 16px; background: #ecfdf5; border-left: 4px solid #10b981; color: #065f46; border-radius: 6px; margin: 16px 0;">
        Ready when you are — sign in anytime to track your daily placement readiness plan.
      </div>`;

  const html = `
    <div style="font-family: Arial, sans-serif; max-width: 540px; margin: 0 auto; padding: 22px; border: 1px solid #e2e8f0; border-radius: 12px; color: #0f172a;">
      <div style="font-size: 12px; text-transform: uppercase; letter-spacing: 1px; color: #4f46e5; font-weight: bold;">Vidhwan Mail Bot</div>
      <h2 style="color: #1e1b4b; margin: 8px 0 12px;">${spec.headline}</h2>
      <p style="line-height: 1.55;">Hello <strong>${safeName}</strong>,</p>
      <p style="line-height: 1.55;">${spec.intro}</p>
      ${otpBlock}
      <hr style="border: none; border-top: 1px solid #e2e8f0; margin: 18px 0;" />
      <p style="font-size: 11px; color: #64748b; margin: 0;">
        Automated message from Vidhwan AI Coaching · Protected by User-ID SHA-256 verification.
      </p>
    </div>
  `;

  return { subject: spec.subject, text: spec.plainIntro, html };
}

function recordBotLog(entry) {
  MAIL_LOG_BUFFER.unshift({ ...entry, timestamp: new Date().toISOString() });
  if (MAIL_LOG_BUFFER.length > MAX_LOGS) {
    MAIL_LOG_BUFFER.length = MAX_LOGS;
  }
}

async function sendWithRetry(transporter, mailOptions, maxAttempts = 3) {
  let lastErr;
  for (let attempt = 1; attempt <= maxAttempts; attempt++) {
    try {
      const info = await transporter.sendMail(mailOptions);
      return { info, attempts: attempt };
    } catch (err) {
      lastErr = err;
      if (attempt < maxAttempts) {
        await new Promise((res) => setTimeout(res, 250 * attempt));
      }
    }
  }
  throw lastErr;
}

/**
 * Automated Nodemailer dispatcher for personalized OTP & welcome emails.
 * Automatically uses real SMTP when SMTP_USER & SMTP_PASS exist in frontend/.env.local,
 * otherwise creates a dummy Ethereal preview inbox cleanly.
 */
export async function dispatchAutomatedMail({ event, to, name, otpCode = "" }) {
  const { subject, text, html } = buildPersonalizedTemplate({ event, name, otpCode });
  const cfg = getSmtpConfig();

  if (cfg.configured) {
    const transporter = getPooledTransporter(cfg);
    const { info, attempts } = await sendWithRetry(transporter, {
      from: cfg.from,
      to,
      subject,
      text,
      html,
    });
    const out = { mode: "smtp", event, to, name, attempts, messageId: info.messageId, previewUrl: null };
    recordBotLog({ status: "sent", ...out });
    return out;
  }

  try {
    const testAccount = await nodemailer.createTestAccount();
    const transporter = nodemailer.createTransport({
      host: "smtp.ethereal.email",
      port: 587,
      secure: false,
      auth: { user: testAccount.user, pass: testAccount.pass },
    });
    const info = await transporter.sendMail({
      from: `"Vidhwan Mail Bot (Preview)" <${testAccount.user}>`,
      to,
      subject,
      text,
      html,
    });
    const previewUrl = nodemailer.getTestMessageUrl(info) || null;
    const out = { mode: "ethereal_preview", event, to, name, attempts: 1, messageId: info.messageId, previewUrl };
    recordBotLog({ status: "sent_preview", ...out });
    return out;
  } catch {
    const fallbackTransport = nodemailer.createTransport({ jsonTransport: true });
    const info = await fallbackTransport.sendMail({ from: cfg.from, to, subject, text, html });
    const out = { mode: "local_json_fallback", event, to, name, attempts: 1, messageId: info.messageId, previewUrl: null };
    recordBotLog({ status: "sent_json_fallback", ...out });
    return out;
  }
}

export async function getMailBotStatus() {
  const cfg = getSmtpConfig();
  let smtpVerified = false;
  let verifyError = null;
  if (cfg.configured) {
    try {
      await getPooledTransporter(cfg).verify();
      smtpVerified = true;
    } catch (err) {
      verifyError = err?.message || "SMTP verification failed";
    }
  }
  return {
    mode: cfg.configured ? "smtp" : "ethereal_preview",
    smtp_configured: cfg.configured,
    smtp_host: cfg.configured ? cfg.host : "smtp.ethereal.email (auto-dummy)",
    smtp_port: cfg.configured ? cfg.port : 587,
    smtp_verified: smtpVerified,
    verify_error: verifyError,
    recent_dispatches: MAIL_LOG_BUFFER.slice(0, 10),
  };
}
