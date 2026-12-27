import react from "@vitejs/plugin-react";
import { defineConfig, loadEnv } from "vite";

// The browser only knows one address. Each path goes to the service that handles it.
// This is for your computer. vercel.mjs does the same for the live site.
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, import.meta.dirname, "");
  const proxy = {
    "/api/users": env.USER_URL,
    "/api/resumes": env.RESUME_URL,
    "/api/interviews": env.INTERVIEW_URL,
    "/api/evaluations": env.EVALUATION_URL,
    "/api/speech": env.SPEECH_URL,
  };
  return {
    plugins: [react()],
    server: { proxy, port: 5173, strictPort: true },
    preview: { proxy, port: 5173, strictPort: true },
  };
});
