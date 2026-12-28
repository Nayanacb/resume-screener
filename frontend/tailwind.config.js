/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["Inter", "ui-sans-serif", "system-ui", "sans-serif"],
        display: ["'Plus Jakarta Sans'", "Inter", "ui-sans-serif", "sans-serif"],
      },
      colors: {
        ink: { 50: "#f6f7f9", 100: "#eceef2", 200: "#d5d9e2", 300: "#b1b8c7", 400: "#8791a7", 500: "#68738c", 600: "#535c73", 700: "#444b5e", 800: "#2b3040", 900: "#1a1d29", 950: "#0f111a" },
        brand: { 50: "#eefbf6", 100: "#d5f5e8", 200: "#aeead5", 300: "#79d9bc", 400: "#43c09e", 500: "#20a584", 600: "#13856b", 700: "#116a58", 800: "#125448", 900: "#11463d", 950: "#062823" },
      },
      boxShadow: {
        card: "0 1px 2px rgba(16,24,40,.04), 0 1px 3px rgba(16,24,40,.06)",
        lift: "0 4px 12px -2px rgba(16,24,40,.08), 0 2px 4px -2px rgba(16,24,40,.04)",
      },
      keyframes: {
        "fade-in": { from: { opacity: 0, transform: "translateY(4px)" }, to: { opacity: 1, transform: "none" } },
      },
      animation: { "fade-in": "fade-in .25s ease-out both" },
    },
  },
  plugins: [],
};
