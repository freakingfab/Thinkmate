import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import path from "node:path";

// The backend (FastAPI Learning Engine + AI Module) runs on 127.0.0.1:8000.
// During dev we proxy /api and /ai to it so the SPA and backend share an origin
// and cookies/auth headers behave the same as in production behind a gateway.
const BACKEND_TARGET = process.env.VITE_API_PROXY_TARGET ?? "http://127.0.0.1:8000";

export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./src"),
    },
  },
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: BACKEND_TARGET,
        changeOrigin: true,
      },
      "/ai": {
        target: BACKEND_TARGET,
        changeOrigin: true,
      },
    },
  },
});
