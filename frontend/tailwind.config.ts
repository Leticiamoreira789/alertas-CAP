import type { Config } from "tailwindcss";

export default {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}", "./lib/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        paper: "#F5F4F0",
        surface: "#FDFCFA",
        line: "#E2E0D8",
        ink: "#1D1C1A",
        mute: "#6B685F",
        graphite: { DEFAULT: "#22252A", 2: "#2C3036", 3: "#3A3F46" },
        n1: "#15803D",
        n2: "#CA8A04",
        n3: "#EA580C",
        n4: "#B91C1C",
      },
      fontFamily: {
        sans: ["var(--font-sans)", "system-ui", "sans-serif"],
        display: ["var(--font-display)", "Georgia", "serif"],
        mono: ["var(--font-mono)", "ui-monospace", "monospace"],
      },
      borderRadius: { panel: "6px" },
    },
  },
  plugins: [],
} satisfies Config;
