function Message({ message }) {
  return (
    <div className={`message ${message.role}`}>
      <div className="bubble">{message.text}</div>
      {message.tools && message.tools.length > 0 && (
        <div className="meta">Tools used: {message.tools.map((t) => t.name).join(", ")}</div>
      )}
      {message.ms ? <div className="meta">{message.ms} ms</div> : null}
    </div>
  );
}

export default Message;
