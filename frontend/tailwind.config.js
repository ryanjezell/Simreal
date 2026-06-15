/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        background: "#09090b",
        panel: "#111113",
        panel2: "#18181b",
        border: "#27272a",
        positive: "#21c55d",
        caution: "#f59e0b",
        negative: "#ef4444",
        electric: "#22d3ee"
      }
    }
  },
  plugins: []
};
