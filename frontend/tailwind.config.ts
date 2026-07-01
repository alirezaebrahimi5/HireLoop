import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        brand: {
          50: "#eef4ff",
          100: "#dbe6fe",
          200: "#bfdbfe",
          500: "#3b6fe0",
          600: "#2f59c4",
          700: "#264aa3",
        },
      },
    },
  },
  plugins: [],
};

export default config;
