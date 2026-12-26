import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react()],
  server: { port: 5173, proxy: { "/api": "http://127.0.0.1:8786" } },
  build: { outDir: "../flyover/static", emptyOutDir: true, chunkSizeWarningLimit: 700 },
});
