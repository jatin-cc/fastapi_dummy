import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Frontend chalega http://localhost:5173 par.
// Backend CORS me 5173 already allowed hai (app/main.py -> CORSMiddleware).
export default defineConfig({
  plugins: [react()],
  server: { port: 5173 },
});
