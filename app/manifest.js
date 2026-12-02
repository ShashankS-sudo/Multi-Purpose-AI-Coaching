export default function manifest() {
  return {
    name: "Vidhwan Labs",
    short_name: "Vidhwan",
    description:
      "Vidhwan Labs brings structured learning, deterministic practice, coding sandboxes, and safety-guarded AI coaching together in one workspace.",
    start_url: "/",
    display: "standalone",
    background_color: "#F1F5F9",
    theme_color: "#13263D",
    icons: [
      {
        src: "/icon.svg",
        sizes: "any",
        type: "image/svg+xml",
      },
    ],
  };
}
