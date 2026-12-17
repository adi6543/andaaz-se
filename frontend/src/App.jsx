import { useRef, useState } from "react";
import { MOCK_RECIPE, MOCK_TRANSCRIPT } from "./mockData";

export default function App() {
  const [audioFile, setAudioFile] = useState(null);
  const [isRecording, setIsRecording] = useState(false);
  const [recordingSeconds, setRecordingSeconds] = useState(0);
  const [transcript, setTranscript] = useState(MOCK_TRANSCRIPT);
  const [recipe, setRecipe] = useState(MOCK_RECIPE);
  const [checkedIngredients, setCheckedIngredients] = useState({});
  const [statusMessage, setStatusMessage] = useState(
    "Showing sample Hinglish recipe (mock mode)."
  );

  const fileInputRef = useRef(null);
  const mediaRecorderRef = useRef(null);
  const timerRef = useRef(null);

  const startRecording = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const recorder = new MediaRecorder(stream);
      const chunks = [];

      recorder.ondataavailable = (event) => {
        if (event.data.size > 0) chunks.push(event.data);
      };

      recorder.onstop = () => {
        const blob = new Blob(chunks, { type: "audio/webm" });
        const recordedFile = new File([blob], "dadi-voice-note.webm", {
          type: "audio/webm",
        });
        setAudioFile(recordedFile);
        setStatusMessage("Voice note recorded locally. Click Transcribe to preview.");
        stream.getTracks().forEach((track) => track.stop());
      };

      mediaRecorderRef.current = recorder;
      recorder.start();
      setIsRecording(true);
      setRecordingSeconds(0);
      timerRef.current = setInterval(() => {
        setRecordingSeconds((prev) => prev + 1);
      }, 1000);
    } catch {
      setStatusMessage(
        "Microphone unavailable. You can upload an audio file or load the sample."
      );
    }
  };

  const stopRecording = () => {
    if (mediaRecorderRef.current && isRecording) {
      mediaRecorderRef.current.stop();
      setIsRecording(false);
      clearInterval(timerRef.current);
    }
  };

  const handleFileChange = (event) => {
    const file = event.target.files?.[0];
    if (file) {
      setAudioFile(file);
      setStatusMessage(`Loaded "${file.name}". Ready to transcribe.`);
    }
  };

  const handleMockTranscribe = () => {
    setTranscript(MOCK_TRANSCRIPT);
    setStatusMessage("Mock Hinglish transcript loaded. Feel free to edit it below.");
  };

  const handleGenerateRecipe = () => {
    const trimmed = transcript.trim();
    if (!trimmed) return;

    const sentences = trimmed
      .split(/[.!?।]+/)
      .map((s) => s.trim())
      .filter(Boolean);

    setRecipe({
      ...MOCK_RECIPE,
      steps: sentences.length > 0 ? sentences : MOCK_RECIPE.steps,
    });
    setCheckedIngredients({});
    setStatusMessage("Recipe card updated from your transcript (mock preview).");
  };

  const toggleIngredient = (index) => {
    setCheckedIngredients((prev) => ({ ...prev, [index]: !prev[index] }));
  };

  return (
    <div className="page-shell">
      <header className="hero-header">
        <div>
          <span className="brand-pill">Andaaz Se • Rasoi Studio</span>
          <h1 className="hero-title">Dadi&apos;s Spoken Recipes, Preserved</h1>
          <p className="hero-subtitle">
            Record or upload Hindi &amp; Hinglish cooking instructions, refine the
            transcript, and turn family &ldquo;andaaz&rdquo; into a clear recipe card.
          </p>
        </div>
        <div className="mock-badge">Local Mock Mode • Ready for API Wiring</div>
      </header>

      <main className="workspace-grid">
        <div className="stack-col">
          <section className="panel-card">
            <div className="panel-heading">
              <h2>1. Kitchen Audio</h2>
              <span className="step-tag">Hindi / Hinglish</span>
            </div>

            <div className="audio-actions">
              <button
                type="button"
                className={`btn ${isRecording ? "btn-recording" : "btn-primary"}`}
                onClick={isRecording ? stopRecording : startRecording}
              >
                {isRecording
                  ? `Stop Recording (${recordingSeconds}s)`
                  : "Record Voice Note"}
              </button>

              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => fileInputRef.current?.click()}
              >
                Upload Audio
              </button>
              <input
                ref={fileInputRef}
                type="file"
                accept="audio/*"
                className="hidden-input"
                onChange={handleFileChange}
              />

              <button
                type="button"
                className="btn btn-secondary"
                onClick={handleMockTranscribe}
              >
                Transcribe (Mock)
              </button>
            </div>

            <div className="audio-meta">
              <span>
                {audioFile
                  ? `Selected: ${audioFile.name}`
                  : "No audio file selected yet — using sample recipe"}
              </span>
              {audioFile && (
                <span>{Math.max(1, Math.round(audioFile.size / 1024))} KB</span>
              )}
            </div>

            {statusMessage && <p className="status-banner">{statusMessage}</p>}
          </section>

          <section className="panel-card">
            <div className="panel-heading">
              <h2>2. Editable Transcript</h2>
              <span className="step-tag">Hinglish Draft</span>
            </div>

            <textarea
              className="transcript-box"
              value={transcript}
              onChange={(e) => setTranscript(e.target.value)}
              placeholder="Yahan Dadi ki recipe ka transcript dikhega..."
            />

            <div className="audio-actions" style={{ marginBottom: 0 }}>
              <button
                type="button"
                className="btn btn-spice"
                onClick={handleGenerateRecipe}
                disabled={!transcript.trim()}
              >
                Extract Recipe Card
              </button>
            </div>
            <p className="helper-note" style={{ marginTop: "0.6rem" }}>
              Tip: Edit any ingredient or step in Hinglish above, then click Extract
              Recipe Card.
            </p>
          </section>
        </div>

        <section className="panel-card recipe-card">
          <div className="recipe-header">
            <div>
              <span className="step-tag" style={{ marginBottom: "0.45rem", display: "inline-block" }}>
                Heirloom Recipe Card
              </span>
              <h2 className="recipe-title">{recipe.title}</h2>
            </div>
            <span className="time-badge">⏱ {recipe.cooking_time}</span>
          </div>

          <h3 className="section-label">Ingredients</h3>
          <ul className="ingredients-list">
            {recipe.ingredients.map((item, idx) => {
              const isChecked = !!checkedIngredients[idx];
              return (
                <li
                  key={`${item.name}-${idx}`}
                  className={`ingredient-item ${isChecked ? "checked" : ""}`}
                >
                  <label>
                    <input
                      type="checkbox"
                      checked={isChecked}
                      onChange={() => toggleIngredient(idx)}
                    />
                    <span>
                      <span className="qty-pill">
                        {item.quantity} {item.unit}
                      </span>{" "}
                      {item.name}
                    </span>
                  </label>
                </li>
              );
            })}
          </ul>

          <h3 className="section-label">Method</h3>
          <ol className="steps-list">
            {recipe.steps.map((step, idx) => (
              <li key={idx}>{step}</li>
            ))}
          </ol>
        </section>
      </main>
    </div>
  );
}
