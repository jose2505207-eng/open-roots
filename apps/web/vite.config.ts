import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// Dev-server proxy keeps the SPA same-origin with the core API locally.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": "http://localhost:8000",
      "/health": "http://localhost:8000",
      "/ready": "http://localhost:8000",
    },
  },
});
