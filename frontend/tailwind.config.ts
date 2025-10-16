import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: "class",
  content: [
    "./src/**/*.{js,ts,jsx,tsx,mdx}",
    "./styles/**/*.{css,scss}"
  ],
  theme: {
    extend: {
      colors: {
        background: "rgb(4 6 10)",
        foreground: "rgb(226 232 240)"
      }
    }
  },
  plugins: []
};

export default config;
