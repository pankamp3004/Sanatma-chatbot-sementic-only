import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
      },
      colors: {
        brand: {
          50:  "#fdf8f0",
          100: "#faefd8",
          500: "#c97a2e",
          600: "#a8621e",
          700: "#8a4f16",
        },
      },
      typography: {
        DEFAULT: {
          css: {
            maxWidth: "none",
            color: "inherit",
            a: { color: "#c97a2e" },
            code: {
              backgroundColor: "#f3f4f6",
              padding: "2px 4px",
              borderRadius: "4px",
              fontWeight: "400",
            },
          },
        },
      },
    },
  },
  plugins: [],
};

export default config;
