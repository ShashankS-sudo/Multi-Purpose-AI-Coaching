import nodemailer from "nodemailer";

export async function sendAuthOtpEmail({ to, name, otpCode, purpose }) {
  const isLogin = purpose === "login";
  const subject = isLogin
    ? "Your Vidhwan Coaching Login Verification Code"
    : "Verify Your Vidhwan Coaching Account";

  const html = `
    <div style="font-family: Arial, sans-serif; max-width: 520px; margin: 0 auto; padding: 20px; border: 1px solid #e2e8f0; border-radius: 10px;">
      <h2 style="color: #312e81; margin-bottom: 8px;">Vidhwan AI Coaching Platform</h2>
      <p>Hello <strong>${name || "Learner"}</strong>,</p>
      <p>${
        isLogin
          ? "Use the one-time verification code below to complete your sign-in:"
          : "Welcome! Use the verification code below to activate your account:"
      }</p>
      <div style="font-size: 28px; font-weight: bold; letter-spacing: 6px; padding: 14px; background: #eef2ff; color: #1e1b4b; text-align: center; border-radius: 8px; margin: 18px 0;">
        ${otpCode}
      </div>
      <p style="font-size: 12px; color: #64748b;">This code expires in 10 minutes. Your account access is protected by SHA-256 user-key verification.</p>
    </div>
  `;

  const smtpUser = process.env.SMTP_USER;
  const smtpPass = process.env.SMTP_PASS;
  const smtpHost = process.env.SMTP_HOST || "smtp.gmail.com";
  const smtpPort = Number(process.env.SMTP_PORT || 587);
  const fromAddr = process.env.SMTP_FROM || `"Vidhwan Coaching" <${smtpUser || "noreply@vidhwanlabs.local"}>`;

  if (smtpUser && smtpPass) {
    const transporter = nodemailer.createTransport({
      host: smtpHost,
      port: smtpPort,
      secure: smtpPort === 465,
      auth: { user: smtpUser, pass: smtpPass },
    });
    const info = await transporter.sendMail({ from: fromAddr, to, subject, html });
    return { mode: "smtp", messageId: info.messageId, previewUrl: null };
  }

  // Automatic Ethereal test account (real Nodemailer SMTP preview) or JSON fallback
  try {
    const testAccount = await nodemailer.createTestAccount();
    const transporter = nodemailer.createTransport({
      host: "smtp.ethereal.email",
      port: 587,
      secure: false,
      auth: { user: testAccount.user, pass: testAccount.pass },
    });
    const info = await transporter.sendMail({
      from: `"Vidhwan Coaching (Test)" <${testAccount.user}>`,
      to,
      subject,
      html,
    });
    return {
      mode: "ethereal_preview",
      messageId: info.messageId,
      previewUrl: nodemailer.getTestMessageUrl(info) || null,
    };
  } catch {
    const fallbackTransport = nodemailer.createTransport({ jsonTransport: true });
    const info = await fallbackTransport.sendMail({ from: fromAddr, to, subject, html });
    return { mode: "local_json_fallback", messageId: info.messageId, previewUrl: null };
  }
}
