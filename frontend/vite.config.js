import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

const api = "http://127.0.0.1:" + (process.env.ANDAAZ_API_PORT || "8000");

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    strictPort: true,
    proxy: {
      "/voice-recipe": api,
      "/extract-recipe": api,
      "/review-transcript": api,
      "/transcribe-audio": api,
      "/health": api,
    },
  },
});
