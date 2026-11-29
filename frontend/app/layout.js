import { Geist, Geist_Mono } from "next/font/google";
import "./globals.css";
import { AccessibilityProvider } from "./components/AccessibilityProvider";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata = {
  title: "Vidhwan Coaching Engine — Accessible & Secure Platform",
  description: "Multi-purpose AI coaching with Nodemailer OTP, SHA-256 verification, and Blind/Deaf accessibility",
};

export default function RootLayout({ children }) {
  return (
    <html
      lang="en"
      className={`${geistSans.variable} ${geistMono.variable} h-full antialiased`}
    >
      <body className="min-h-full bg-slate-950 text-slate-100">
        <AccessibilityProvider>{children}</AccessibilityProvider>
      </body>
    </html>
  );
}
