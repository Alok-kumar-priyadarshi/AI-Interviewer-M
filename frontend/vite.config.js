import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// The browser only knows one address. Each path goes to the service that handles it.
// On Windows, "localhost" is 0.2 seconds slower than 127.0.0.1 for each connection.
const proxy = {
  "/api/users": "http://127.0.0.1:8001",
  "/api/resumes": "http://127.0.0.1:8002",
  "/api/interviews": "http://127.0.0.1:8003",
  "/api/evaluations": "http://127.0.0.1:8004",
  "/api/speech": "http://127.0.0.1:8005",
};

export default defineConfig({
  plugins: [react()],
  server: { proxy, port: 5173, strictPort: true },
  preview: { proxy, port: 5173, strictPort: true },
});
