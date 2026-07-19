import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// Dev-server proxy keeps the SPA same-origin with the core API locally.
// Ports 5273/8100 avoid the standalone Keyline Studio dev stack (5173/8000)
// so both platforms can run side by side during the migration.
const API_TARGET = process.env.OPENROOTS_API_URL ?? "http://localhost:8100";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5273,
    proxy: {
      "/api": API_TARGET,
      "/health": API_TARGET,
      "/ready": API_TARGET,
    },
  },
});
