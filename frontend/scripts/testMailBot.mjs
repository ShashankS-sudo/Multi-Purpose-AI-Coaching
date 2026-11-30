import { dispatchAutomatedMail, getMailBotStatus } from "../lib/mailBot.js";

async function run() {
  const status = await getMailBotStatus();
  console.log("Mail Bot Status:", JSON.stringify({
    mode: status.mode,
    smtp_configured: status.smtp_configured,
    smtp_host: status.smtp_host,
  }));

  for (const [event, otpCode] of [
    ["register", "123456"],
    ["login", "654321"],
    ["resend", "998877"],
    ["welcome", ""],
  ]) {
    const res = await dispatchAutomatedMail({
      event,
      to: "shashank.dummy@example.com",
      name: "Shashank",
      otpCode,
    });
    console.log(`[PASS] ${event} -> mode=${res.mode} id=${res.messageId} preview=${res.previewUrl || "none"}`);
  }
}

run().catch((err) => {
  console.error("Mail bot test failed:", err);
  process.exit(1);
});
