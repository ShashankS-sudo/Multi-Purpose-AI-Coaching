import { dispatchAutomatedMail, getMailBotStatus } from "./mailBot";

export async function sendAuthOtpEmail({ to, name, otpCode, purpose }) {
  const event = purpose === "login" ? "login" : purpose === "resend" ? "resend" : "register";
  return dispatchAutomatedMail({ event, to, name, otpCode });
}

export async function sendWelcomeEmail({ to, name }) {
  return dispatchAutomatedMail({ event: "welcome", to, name });
}

export { dispatchAutomatedMail, getMailBotStatus };
