import { useState } from "react";
import { addTask, deleteMemory, deleteReminder, deleteTask, setTaskDone } from "../services/api";

const TABS = ["Tasks", "Reminders", "Memories", "History", "Stats"];

function formatTime(iso) {
  const date = new Date(iso);
  return isNaN(date) ? iso : date.toLocaleString([], { dateStyle: "medium", timeStyle: "short" });
}

function Dashboard({ data, onChange }) {
  const [tab, setTab] = useState("Tasks");
  const [newTask, setNewTask] = useState("");

  if (!data) {
    return <aside className="dashboard"><p className="muted">Loading dashboard...</p></aside>;
  }

  async function run(action) {
    try {
      await action();
    } finally {
      onChange();
    }
  }

  async function handleAddTask(event) {
    event.preventDefault();
    if (!newTask.trim()) return;
    await run(() => addTask(newTask.trim()));
    setNewTask("");
  }

  return (
    <aside className="dashboard">
      <div className="tabs">
        {TABS.map((name) => (
          <button key={name} className={tab === name ? "active" : ""} onClick={() => setTab(name)}>
            {name}
          </button>
        ))}
      </div>

      {tab === "Tasks" && (
        <div>
          <form onSubmit={handleAddTask} className="inline-form">
            <input value={newTask} onChange={(e) => setNewTask(e.target.value)} placeholder="Add a task" />
            <button type="submit">Add</button>
          </form>
          {data.tasks.length === 0 && <p className="muted">No tasks yet.</p>}
          {data.tasks.map((task) => (
            <div className="row" key={task.id}>
              <label className={task.done ? "done" : ""}>
                <input
                  type="checkbox"
                  checked={!!task.done}
                  onChange={(e) => run(() => setTaskDone(task.id, e.target.checked))}
                />
                {task.title}
              </label>
              <button className="link" onClick={() => run(() => deleteTask(task.id))}>Delete</button>
            </div>
          ))}
        </div>
      )}

      {tab === "Reminders" && (
        <div>
          {data.reminders.length === 0 && <p className="muted">No upcoming reminders. Try: "Remind me in 2 minutes to stretch".</p>}
          {data.reminders.map((reminder) => (
            <div className="row" key={reminder.id}>
              <span>
                {reminder.text}
                <small className="muted"> {formatTime(reminder.remind_at)}</small>
              </span>
              <button className="link" onClick={() => run(() => deleteReminder(reminder.id))}>Delete</button>
            </div>
          ))}
        </div>
      )}

      {tab === "Memories" && (
        <div>
          {data.memories.length === 0 && <p className="muted">Nothing saved yet. Try: "Remember that I prefer English".</p>}
          {data.memories.map((memory) => (
            <div className="row" key={memory.id}>
              <span>{memory.content}</span>
              <button className="link" onClick={() => run(() => deleteMemory(memory.id))}>Delete</button>
            </div>
          ))}
        </div>
      )}

      {tab === "History" && (
        <div>
          {data.history.length === 0 && <p className="muted">No conversations yet.</p>}
          {data.history.map((item) => (
            <p key={item.id} className="history-item">
              <strong>{item.role === "user" ? "You" : "AURA"}:</strong> {item.content}
            </p>
          ))}
        </div>
      )}

      {tab === "Stats" && (
        <div className="stats">
          <p><strong>Requests:</strong> {data.stats.requests}</p>
          <p><strong>Tool calls:</strong> {data.stats.tool_calls}</p>
          <p><strong>Avg speech-to-text:</strong> {data.stats.avg_stt_ms} ms</p>
          <p><strong>Avg AI response:</strong> {data.stats.avg_llm_ms} ms</p>
          <hr />
          <p><strong>LLM:</strong> {data.settings.llm_model}</p>
          <p><strong>Whisper model:</strong> {data.settings.whisper_model}</p>
          <p><strong>Languages:</strong> {data.settings.languages.join(", ")}</p>
        </div>
      )}
    </aside>
  );
}

export default Dashboard;
