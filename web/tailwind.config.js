/** @type {import('tailwindcss').Config} */
export default {
  darkMode: ["class"],
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        navy: {
          950: "#0B1220",
          900: "#111A2E",
          850: "#162138",
          800: "#1E2B45",
        },
        teal: {
          accent: "#00D4AA",
        },
        silver: {
          steel: "#AAB7C4",
        },
        bullish: "#16C784",
        bearish: "#EA3943",
        amber: {
          kestrel: "#F0B44D",
        },
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "SFMono-Regular", "monospace"],
      },
    },
  },
  plugins: [],
};
