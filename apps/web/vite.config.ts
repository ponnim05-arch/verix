/// <reference types="vitest/config" />
import react from "@vitejs/plugin-react";
import path from "node:path";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      "@": path.resolve(import.meta.dirname, "src"),
      "@contract": path.resolve(import.meta.dirname, "../../packages/contract"),
    },
  },
  server: { port: 5173, proxy: { "/api": process.env.VITE_API_PROXY ?? "http://localhost:8000" } },
  test: { environment: "jsdom", globals: true, setupFiles: ["tests/setup.ts"], include: ["src/**/*.test.{ts,tsx}", "tests/unit/**/*.test.{ts,tsx}"] },
});
