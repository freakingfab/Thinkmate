/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      // Warm, encouraging, child-friendly palette. Soft and inviting rather
      // than a clinical school-portal look. `brand` is the single primary
      // action colour; `sky`/`sun`/`grass`/`berry` add friendly accents.
      colors: {
        brand: {
          50: "#eef6ff",
          100: "#d9ebff",
          200: "#bcdcff",
          300: "#8ec6ff",
          400: "#59a6ff",
          500: "#3385f6",
          600: "#2069e0",
          700: "#1b54b5",
          800: "#1c478f",
          900: "#1c3f72",
        },
        sun: {
          100: "#fff4d6",
          300: "#ffd766",
          500: "#f7b500",
        },
        grass: {
          100: "#e3f9e5",
          300: "#94e6a0",
          500: "#2fb457",
          600: "#22913f",
        },
        berry: {
          100: "#ffe6f1",
          300: "#ff9dc4",
          500: "#f2519a",
        },
        cream: "#fffaf3",
      },
      fontFamily: {
        // Rounded, friendly system stack; falls back gracefully everywhere.
        display: [
          "\"Baloo 2\"",
          "\"Comic Sans MS\"",
          "\"Segoe UI Rounded\"",
          "ui-rounded",
          "system-ui",
          "sans-serif",
        ],
        body: ["\"Nunito\"", "ui-rounded", "system-ui", "sans-serif"],
      },
      borderRadius: {
        // Generous, pill-like rounding for a soft feel.
        xl: "1rem",
        "2xl": "1.5rem",
        "3xl": "2rem",
      },
      boxShadow: {
        soft: "0 10px 30px -12px rgba(32, 105, 224, 0.35)",
        pop: "0 6px 0 0 rgba(0, 0, 0, 0.08)",
      },
      keyframes: {
        "pop-in": {
          "0%": { transform: "scale(0.9)", opacity: "0" },
          "100%": { transform: "scale(1)", opacity: "1" },
        },
        wiggle: {
          "0%, 100%": { transform: "rotate(-2deg)" },
          "50%": { transform: "rotate(2deg)" },
        },
      },
      animation: {
        "pop-in": "pop-in 0.25s ease-out",
        wiggle: "wiggle 0.4s ease-in-out",
      },
    },
  },
  plugins: [],
};
