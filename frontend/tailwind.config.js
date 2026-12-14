/** @type {import('tailwindcss').Config} */
export default {
  darkMode: ["class"],
  content: ["./index.html", "./src/**/*.{ts,tsx,js,jsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "SFMono-Regular", "monospace"],
      },
      colors: {
        "bg-main": "rgb(var(--bg-main) / <alpha-value>)",
        "bg-secondary": "rgb(var(--bg-secondary) / <alpha-value>)",
        "bg-card": "rgb(var(--bg-card) / <alpha-value>)",
        "border-subtle": "var(--border-subtle)",
        "text-primary": "rgb(var(--text-primary) / <alpha-value>)",
        "text-muted": "rgb(var(--text-muted) / <alpha-value>)",
        accent: {
          emerald: "#10B981",
          cyan: "#06B6D4",
        },
        risk: {
          low: "#10B981",
          suspicious: "#F59E0B",
          high: "#EF4444",
        },
      },
      boxShadow: {
        glass: "0 8px 32px rgba(2, 6, 23, 0.45)",
      },
    },
  },
  plugins: [require("tailwindcss-animate")],
};
