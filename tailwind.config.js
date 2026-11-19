/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        paper: "#F4F6F2",
        ink: "#16241B",
        muted: "#5B6B60",
        line: "#DDE3DA",
        amber: "#D99A1E",
        tomato: "#D4402D",
        leaf: { DEFAULT: "#2E6B45", dark: "#1F4A30", light: "#E3EFE6" },
      },
      fontFamily: { sans: ['"IBM Plex Sans"', "system-ui", "sans-serif"] },
    },
  },
  plugins: [],
};
