/** @type {import('tailwindcss').Config} */
export default {
  darkMode: ["class"],
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "sans-serif"],
        display: ["Space Grotesk", "Inter", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "SFMono-Regular", "monospace"],
      },
      colors: {
        navy: {
          950: "#040814",
          900: "#071022",
          850: "#0b1630",
          800: "#102042",
          700: "#172d59",
        },
        holo: {
          cyan: "#22d3ee",
          turquoise: "#14b8a6",
          violet: "#8b5cf6",
        },
      },
      boxShadow: {
        "holo-sm": "0 0 16px -4px rgba(34, 211, 238, 0.22)",
        "holo-md": "0 8px 32px -6px rgba(2, 8, 23, 0.72), 0 0 24px -8px rgba(34, 211, 238, 0.25)",
      },
      keyframes: {
        "radar-spin": {
          "0%": { transform: "rotate(0deg)" },
          "100%": { transform: "rotate(360deg)" },
        },
        "pulse-ring": {
          "0%": { transform: "scale(0.85)", opacity: "0.85" },
          "70%": { transform: "scale(2.1)", opacity: "0" },
          "100%": { transform: "scale(2.1)", opacity: "0" },
        },
      },
      animation: {
        "radar-spin": "radar-spin 12s linear infinite",
        "pulse-ring": "pulse-ring 2.2s cubic-bezier(0.215, 0.61, 0.355, 1) infinite",
      },
    },
  },
  plugins: [],
};
