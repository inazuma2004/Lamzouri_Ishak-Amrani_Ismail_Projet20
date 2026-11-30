import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

// L'interface est servie par l'API elle-même (même origine : ni CORS, ni second serveur).
// En développement, Vite relaie les appels vers l'API lancée par « incidents serve ».
const API = process.env.API_URL ?? "http://127.0.0.1:8000";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  build: { outDir: "../incidents_app/web", emptyOutDir: true },
  test: { environment: "node" }, // fetch, Response et AbortSignal existent dans Node 22 ; window est simulé
  server: {
    fs: { allow: [".."] }, // l'échantillon data/sample est lu hors du dossier web
    proxy: Object.fromEntries(["/v1", "/info", "/health"].map((r) => [r, API])),
  },
});
