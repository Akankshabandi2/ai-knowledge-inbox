import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      // lets the frontend call /ingest, /items, /query directly without CORS headaches in dev
      "/ingest": "http://localhost:8000",
      "/items": "http://localhost:8000",
      "/query": "http://localhost:8000",
      "/health": "http://localhost:8000",
    },
  },
});
