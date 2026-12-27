// All calls to the backend.

// Kept in memory only, so no script can find it in the browser's storage.
let accessToken = null;
let refreshing = null;
let onLoggedOut = () => {};

export class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

/** The app is told when the login has ended. */
export function setLoggedOutHandler(handler) {
  onLoggedOut = handler;
}

// Account

export async function register(data) {
  return startSession(await send("POST", "/api/users/register", { json: data }));
}

export async function login(email, password) {
  return startSession(await send("POST", "/api/users/login", { json: { email, password } }));
}

/** Get a new access token with the login cookie. Calls at the same moment share one request. */
export function refresh() {
  refreshing ??= send("POST", "/api/users/refresh")
    .then(startSession)
    .finally(() => {
      refreshing = null;
    });
  return refreshing;
}

export async function logout() {
  await send("POST", "/api/users/logout");
  accessToken = null;
}

export async function deleteAccount(password) {
  await request("DELETE", "/api/users/me", { json: { password } });
  accessToken = null;
}

// Resumes

export const listResumes = () => request("GET", "/api/resumes");
export const processResume = (id) => request("POST", `/api/resumes/${id}/process`);
export const deleteResume = (id) => request("DELETE", `/api/resumes/${id}`);
export const downloadResume = (id) => request("GET", `/api/resumes/${id}/file`, { as: "blob" });

export function uploadResume(file) {
  const form = new FormData();
  form.append("file", file);
  return request("POST", "/api/resumes", { body: form });
}

// Interviews

export const listInterviews = () => request("GET", "/api/interviews");
export const getInterview = (id) => request("GET", `/api/interviews/${id}`);
export const finishInterview = (id) => request("POST", `/api/interviews/${id}/finish`);
export const deleteInterview = (id) => request("DELETE", `/api/interviews/${id}`);

export function startInterview(resumeId, level) {
  return request("POST", "/api/interviews", { json: { resume_id: resumeId, level } });
}

/** An empty answer means skipped. */
export function answerQuestion(id, questionId, answer) {
  return request("POST", `/api/interviews/${id}/answer`, { json: { question_id: questionId, answer } });
}

// Results

export const scoreAnswers = (id) => request("POST", `/api/evaluations/${id}/score`);
export const getResult = (id) => request("GET", `/api/evaluations/${id}`);
export const getProgress = (level) => request("GET", `/api/evaluations/progress?level=${level}`);

// Voice

export async function voiceToText(recording) {
  return (await request("POST", "/api/speech", { body: recording })).text;
}

export function textToVoice(text) {
  return request("POST", "/api/speech/voice", { json: { text }, as: "blob" });
}

function startSession({ access_token, name }) {
  accessToken = access_token;
  return { name };
}

/** A call that needs a login. If the access token is too old, it gets a new one and tries once more. */
async function request(method, path, options) {
  try {
    return await send(method, path, options);
  } catch (error) {
    if (error.status !== 401) throw error;
  }
  try {
    await refresh();
  } catch (error) {
    if (error.status === 401) {
      accessToken = null;
      onLoggedOut();
    }
    throw error;
  }
  return send(method, path, options);
}

async function send(method, path, { json, body, as = "json" } = {}) {
  const headers = {};
  if (accessToken) headers.Authorization = `Bearer ${accessToken}`;
  if (json) headers["Content-Type"] = "application/json";
  let response;
  try {
    response = await fetch(path, { method, headers, body: json ? JSON.stringify(json) : body });
  } catch {
    throw new ApiError(0, "The server cannot be reached. Please check your connection.");
  }
  if (!response.ok) throw new ApiError(response.status, await readError(response));
  return response.status === 204 ? null : response[as]();
}

async function readError(response) {
  const reply = await response.json().catch(() => null);
  if (typeof reply?.detail === "string") return reply.detail;
  if (response.status === 422) return "Please check what you entered.";
  return "Something went wrong. Please try again.";
}
