// Settings for the live site. Vercel runs this file during the build.

/** The address of a service, from the settings of the Vercel project. */
function addressOf(name) {
  const address = process.env[name]?.trim().replace(/\/+$/, "");
  if (!address?.startsWith("https://")) {
    throw new Error(`${name} is missing. Add the https address of this service to the Vercel project.`);
  }
  return address;
}

// The usual pattern "/api/users/:path*" would add a "/" to short addresses, and break them.
const forward = (path, name) => ({
  source: `/:path(${path}.*)`,
  destination: `${addressOf(name)}/:path`,
});

const headers = {
  "Content-Security-Policy":
    "default-src 'self'; img-src 'self' data:; media-src 'self' blob:; object-src 'none'; " +
    "base-uri 'none'; form-action 'self'; frame-ancestors 'none'",
  "Permissions-Policy": "microphone=(self), camera=(), geolocation=()",
  "Referrer-Policy": "same-origin",
  "X-Content-Type-Options": "nosniff",
};

export const config = {
  framework: "vite",
  rewrites: [
    forward("api/users", "USER_URL"),
    forward("api/resumes", "RESUME_URL"),
    forward("api/interviews", "INTERVIEW_URL"),
    forward("api/evaluations", "EVALUATION_URL"),
    forward("api/speech", "SPEECH_URL"),
    { source: "/((?!api/).*)", destination: "/index.html" }, // Every page of the app
  ],
  headers: [{ source: "/(.*)", headers: Object.entries(headers).map(([key, value]) => ({ key, value })) }],
};
