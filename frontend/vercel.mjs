// Settings for the live site. Vercel runs this file during the build.
//
// The import page of Vercel reads it without running it. So the values in `config` are either written out
// completely, or come from one function call.

const SERVICES = {
  "api/users": "USER_URL",
  "api/resumes": "RESUME_URL",
  "api/interviews": "INTERVIEW_URL",
  "api/evaluations": "EVALUATION_URL",
  "api/speech": "SPEECH_URL",
};

/** The address of a service, from the settings of the Vercel project. */
function addressOf(name) {
  const address = process.env[name]?.trim().replace(/\/+$/, "");
  if (!address?.startsWith("https://")) {
    throw new Error(`${name} is missing. Add the https address of this service to the Vercel project.`);
  }
  return address;
}

function createRewrites() {
  return [
    // The usual pattern "/api/users/:path*" would add a "/" to short addresses, and break them.
    ...Object.entries(SERVICES).map(([path, name]) => ({
      source: `/:path(${path}.*)`,
      destination: `${addressOf(name)}/:path`,
    })),
    { source: "/((?!api/).*)", destination: "/index.html" }, // Every page of the app
  ];
}

export const config = {
  framework: "vite",
  rewrites: createRewrites(),
  headers: [
    {
      source: "/(.*)",
      headers: [
        {
          key: "Content-Security-Policy",
          value:
            "default-src 'self'; img-src 'self' data:; media-src 'self' blob:; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'",
        },
        { key: "Permissions-Policy", value: "microphone=(self), camera=(), geolocation=()" },
        { key: "Referrer-Policy", value: "same-origin" },
        { key: "X-Content-Type-Options", value: "nosniff" },
      ],
    },
  ],
};
