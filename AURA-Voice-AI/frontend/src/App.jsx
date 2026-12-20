import { useCallback, useEffect, useRef, useState } from "react";
import ChatWindow from "./components/ChatWindow";
import Dashboard from "./components/Dashboard";
import VoiceButton from "./components/VoiceButton";
import { getDashboard, getDueReminders, sendMessage, transcribeAudio } from "./services/api";
import { speak, stopSpeaking } from "./services/speech";

function getSessionId() {
  let id = localStorage.getItem("aura_session");
  if (!id) {
    id = crypto.randomUUID ? crypto.randomUUID() : String(Date.now());
    localStorage.setItem("aura_session", id);
  }
  return id;
}

function App() {
  const [sessionId] = useState(getSessionId);
  const [messages, setMessages] = useState([]);
  const [status, setStatus] = useState("idle"); // idle | listening | processing | speaking
  const [input, setInput] = useState("");
  const [error, setError] = useState("");
  const [dashboard, setDashboard] = useState(null);

  const recorderRef = useRef(null);
  const chunksRef = useRef([]);
  const streamRef = useRef(null);
  const statusRef = useRef(status);

  useEffect(() => {
    statusRef.current = status;
  }, [status]);

  const refreshDashboard = useCallback(async () => {
    try {
      setDashboard(await getDashboard());
    } catch {
      // the error banner is shown by chat requests; the dashboard just stays as it was
    }
  }, []);

  const speakReply = useCallback((text, voiceLang) => {
    setStatus("speaking");
    speak(text, voiceLang, () => setStatus("idle"));
  }, []);

  useEffect(() => {
    refreshDashboard();
  }, [refreshDashboard]);

  // Check for due reminders every 15 seconds and announce them.
  useEffect(() => {
    const timer = setInterval(async () => {
      try {
        const { due } = await getDueReminders();
        if (due.length === 0) return;
        const text = due.map((item) => `Reminder: ${item.text}`).join(". ");
        setMessages((prev) => [...prev, { role: "assistant", text }]);
        refreshDashboard();
        if (statusRef.current === "idle") speakReply(text, "en-IN");
      } catch {
        // backend not reachable right now
      }
    }, 15000);
    return () => clearInterval(timer);
  }, [refreshDashboard, speakReply]);

  async function ask(text, language, sttMs) {
    setError("");
    setMessages((prev) => [...prev, { role: "user", text }]);
    setStatus("processing");
    try {
      const result = await sendMessage({ message: text, sessionId, language, sttMs });
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: result.assistant_response,
          tools: result.tool_calls,
          ms: result.timings.llm_ms,
        },
      ]);
      refreshDashboard();
      speakReply(result.assistant_response, result.voice_lang);
    } catch (err) {
      setError(err.message);
      setStatus("idle");
    }
  }

  async function handleRecordingStop() {
    streamRef.current?.getTracks().forEach((track) => track.stop());
    const mimeType = recorderRef.current?.mimeType || "audio/webm";
    const blob = new Blob(chunksRef.current, { type: mimeType });
    setStatus("processing");
    try {
      const heard = await transcribeAudio(blob);
      if (!heard.text) {
        setError("I did not catch that. Please try again.");
        setStatus("idle");
        return;
      }
      await ask(heard.text, heard.language, heard.stt_ms);
    } catch (err) {
      setError(err.message);
      setStatus("idle");
    }
  }

  async function startRecording() {
    setError("");
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;
      const recorder = new MediaRecorder(stream);
      chunksRef.current = [];
      recorder.ondataavailable = (event) => {
        if (event.data.size > 0) chunksRef.current.push(event.data);
      };
      recorder.onstop = handleRecordingStop;
      recorder.start();
      recorderRef.current = recorder;
      setStatus("listening");
    } catch {
      setError("Microphone access was blocked. Allow the microphone in your browser and try again.");
      setStatus("idle");
    }
  }

  function handleVoiceClick() {
    if (status === "processing") return;
    if (status === "listening") {
      recorderRef.current?.stop();
      return;
    }
    if (status === "speaking") stopSpeaking(); // interrupt AURA, then listen
    startRecording();
  }

  function handleSubmit(event) {
    event.preventDefault();
    const text = input.trim();
    if (!text || status === "processing" || status === "listening") return;
    stopSpeaking();
    setInput("");
    ask(text, null, 0);
  }

  return (
    <div className="app">
      <main className="chat-panel">
        <header>
          <h1>AURA</h1>
          <p className="muted">Intelligent Voice AI Assistant</p>
        </header>

        <ChatWindow messages={messages} />

        {error && <div className="error">{error}</div>}

        <VoiceButton status={status} onClick={handleVoiceClick} />

        <form className="input-row" onSubmit={handleSubmit}>
          <input
            value={input}
            onChange={(event) => setInput(event.target.value)}
            placeholder="Or type a message..."
          />
          <button type="submit" disabled={status === "processing" || status === "listening"}>
            Send
          </button>
        </form>
      </main>

      <Dashboard data={dashboard} onChange={refreshDashboard} />
    </div>
  );
}

export default App;
