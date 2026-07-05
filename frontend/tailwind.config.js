/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        // "Kitchen counter at dusk" — warm, food-appropriate, not SaaS-neon.
        ink: "#1b1712", // page background
        panel: "#26211a", // card surface
        panelhi: "#372f24", // lifted border / hover surface
        paper: "#f1e9da", // primary text
        moss: { DEFAULT: "#8faa68", dim: "#6f8752" }, // primary accent — protein, actions
        amber: { DEFAULT: "#e3a548", dim: "#b9843a" }, // energy accent — calories, carbs
        slate: { DEFAULT: "#7c93a6" }, // fat macro
        rust: { DEFAULT: "#c1666b" }, // alerts / over-budget
      },
      fontFamily: {
        display: ["Fraunces", "Georgia", "serif"],
        sans: ["Inter", "system-ui", "sans-serif"],
        mono: ["IBM Plex Mono", "ui-monospace", "Consolas", "monospace"],
      },
      boxShadow: {
        lift: "0 1px 0 0 rgba(241,233,218,0.04) inset, 0 12px 30px -12px rgba(0,0,0,0.55)",
        glow: "0 0 30px -8px rgba(227, 165, 72, 0.35)",
      },
      keyframes: {
        "fade-up": {
          "0%": { opacity: "0", transform: "translateY(8px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
      },
      animation: {
        "fade-up": "fade-up 0.4s ease-out",
      },
    },
  },
  plugins: [],
};
