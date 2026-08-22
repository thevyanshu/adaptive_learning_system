/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        background: "#090d16",
        surface: "#111827",
        surfaceBorder: "#1f293d",
        primary: "#6366f1",
        primaryHover: "#4f46e5",
        accentCyan: "#06b6d4",
        accentEmerald: "#10b981",
        accentAmber: "#f59e0b",
        accentRose: "#f43f5e",
      },
    },
  },
  plugins: [],
};
