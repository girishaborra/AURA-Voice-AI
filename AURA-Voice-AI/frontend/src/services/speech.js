// Voice output using the browser's built-in SpeechSynthesis API.

let currentToken = 0;

export function speak(text, lang = "en-IN", onEnd) {
  const synth = window.speechSynthesis;
  currentToken += 1;
  const token = currentToken;

  if (!synth) {
    if (onEnd) onEnd();
    return;
  }

  synth.cancel();

  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = lang;
  utterance.rate = 1;
  utterance.pitch = 1;

  // Prefer a voice that matches the language, if the computer has one.
  const voices = synth.getVoices();
  const match = voices.find((v) => v.lang === lang) || voices.find((v) => v.lang.startsWith(lang.split("-")[0]));
  if (match) utterance.voice = match;

  // Only report "finished" if this utterance was not cancelled by a newer one.
  const finish = () => {
    if (token === currentToken && onEnd) onEnd();
  };
  utterance.onend = finish;
  utterance.onerror = finish;

  synth.speak(utterance);
}

// Interrupt: stop talking right now.
export function stopSpeaking() {
  currentToken += 1;
  if (window.speechSynthesis) window.speechSynthesis.cancel();
}
