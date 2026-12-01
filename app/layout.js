import "./globals.css";
import { AppProvider } from "@/components/layout/AppProvider";

export const metadata = {
  title: "VidhwanLab · Intelligent Learning & AI Coaching Platform",
  description:
    "Vidhwan Labs brings structured learning, deterministic practice, coding sandboxes, and safety-guarded AI coaching together in one workspace.",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
        <link
          href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Fraunces:opsz,wght@9..144,500;9..144,600&display=swap"
          rel="stylesheet"
        />
      </head>
      <body>
        <AppProvider>{children}</AppProvider>
      </body>
    </html>
  );
}
