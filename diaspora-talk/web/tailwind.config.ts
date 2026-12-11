import type { Config } from "tailwindcss";
const config: Config = { content: ["./app/**/*.{js,ts,jsx,tsx}"], theme: { extend: {
  colors: { ink: "#101114", accent: "#e53935", paper: "#f5f5f2" }
}}, plugins: [] };
export default config;
