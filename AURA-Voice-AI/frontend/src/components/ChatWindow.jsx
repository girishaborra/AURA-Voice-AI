import { useEffect, useRef } from "react";
import Message from "./Message";

const EXAMPLES = [
  "Remember that I am learning Python",
  "Add a task to practise SQL",
  "Remind me in 2 minutes to drink water",
  "Search the web for Python courses",
  "What is machine learning?",
];

function ChatWindow({ messages }) {
  const endRef = useRef(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  return (
    <div className="chat-window">
      {messages.length === 0 && (
        <div className="empty">
          <p>Hi, I am AURA. Tap the microphone or type. Try saying:</p>
          <ul>
            {EXAMPLES.map((example) => (
              <li key={example}>{example}</li>
            ))}
          </ul>
        </div>
      )}
      {messages.map((message, index) => (
        <Message key={index} message={message} />
      ))}
      <div ref={endRef} />
    </div>
  );
}

export default ChatWindow;
