import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      fontFamily: {
        sans: [
          "ui-sans-serif", "-apple-system", "BlinkMacSystemFont", "\"Segoe UI\"", "\"Noto Sans\"",
          "\"Noto Sans Devanagari\"", "\"Noto Sans Tamil\"", "\"Helvetica Neue\"", "Arial", "sans-serif",
        ],
      },
      colors: {
        // The single accent: a quiet ink-indigo, used sparingly for primary actions and links.
        accent: {
          DEFAULT: "#3b4fd8",
          hover: "#3243c0",
          soft: "#eef0fd",
          ink: "#26338f",
        },
      },
      letterSpacing: { label: "0.06em" },
    },
  },
  plugins: [],
};
export default config;
