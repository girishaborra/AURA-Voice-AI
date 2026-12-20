const API_URL = "http://127.0.0.1:8000";

async function request(path, options) {
  let response;
  try {
    response = await fetch(`${API_URL}${path}`, options);
  } catch {
    throw new Error("Cannot reach the AURA backend. Is it running on port 8000?");
  }

  if (!response.ok) {
    let detail = "Request failed";
    try {
      const data = await response.json();
      detail = data.detail || detail;
    } catch {
      // keep the default message
    }
    throw new Error(detail);
  }
  return response.json();
}

function jsonOptions(method, body) {
  return {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  };
}

export function sendMessage({ message, sessionId, language, sttMs }) {
  return request("/chat", jsonOptions("POST", {
    message,
    session_id: sessionId,
    language: language || null,
    stt_ms: sttMs || 0,
  }));
}

export function transcribeAudio(blob) {
  const type = blob.type || "";
  const extension = type.includes("mp4") ? "mp4" : type.includes("ogg") ? "ogg" : "webm";
  const form = new FormData();
  form.append("file", blob, `recording.${extension}`);
  return request("/transcribe", { method: "POST", body: form });
}

export const getDashboard = () => request("/dashboard");
export const getDueReminders = () => request("/reminders/due");
export const addTask = (title) => request("/tasks", jsonOptions("POST", { title }));
export const setTaskDone = (id, done) => request(`/tasks/${id}`, jsonOptions("PATCH", { done }));
export const deleteTask = (id) => request(`/tasks/${id}`, { method: "DELETE" });
export const deleteReminder = (id) => request(`/reminders/${id}`, { method: "DELETE" });
export const deleteMemory = (id) => request(`/memories/${id}`, { method: "DELETE" });
