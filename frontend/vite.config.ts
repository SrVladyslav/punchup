import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

const backend = process.env.API_URL ?? "http://localhost:8000";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 3000,
    strictPort: true,
    // Bind mounts from Windows do not send file events into the container.
    watch: process.env.VITE_POLLING ? { usePolling: true, interval: 500 } : undefined,
    proxy: {
      "/api": backend,
      "/ws": { target: backend, ws: true },
    },
  },
});
