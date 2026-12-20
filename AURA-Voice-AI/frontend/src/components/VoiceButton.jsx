const LABELS = {
  idle: "Tap to speak",
  listening: "Listening... tap to send",
  processing: "Thinking...",
  speaking: "Speaking... tap to interrupt",
};

function VoiceButton({ status, onClick }) {
  return (
    <div className="voice-area">
      <button
        className={`voice-button ${status}`}
        onClick={onClick}
        disabled={status === "processing"}
        aria-label={LABELS[status]}
      >
        <span className="voice-dot" />
      </button>
      <span className="voice-label">{LABELS[status]}</span>
    </div>
  );
}

export default VoiceButton;
