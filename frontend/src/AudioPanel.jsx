import { CookingDialog } from "./Kitchen";
import { useEffect, useRef, useState } from "react";

export default function AudioPanel({ busy, setBusy, onRecipe, recording, setRecording, hidden, recordButton }) {
  const [file, setFile] = useState(null);
  const [url, setUrl] = useState("");
  const [message, setMessage] = useState("");
  const [language, setLanguage] = useState("hinglish");
  const player = useRef(null);
  const [seconds, setSeconds] = useState(0);
  const [provider, setProvider] = useState("");
  const [request, setRequest] = useState(null);
  const [suggest, setSuggest] = useState(true);
  const input = useRef(null);
  const recorder = useRef(null);

  useEffect(() => {
    if (hidden) player.current?.pause();
  }, [hidden]);

  useEffect(() => {
    fetch("/health").then(r => r.json()).then(data => setProvider(data.transcriber_provider))
      .catch(() => setMessage("Voice service unavailable. Please try again shortly."));
    return () => recorder.current?.stream.getTracks().forEach(track => track.stop());
  }, []);

  useEffect(() => {
    if (!file) return;
    const src = URL.createObjectURL(file);
    setUrl(src);
    return () => URL.revokeObjectURL(src);
  }, [file]);

  useEffect(() => {
    if (!recording) return;
    const timer = setInterval(() => setSeconds(n => n + 1), 1000);
    return () => clearInterval(timer);
  }, [recording]);

  useEffect(() => {
    if (seconds >= 179 && recorder.current?.state === "recording") recorder.current.stop();
  }, [seconds]);

  function selectFile(selected) {
    if (!selected) return;
    if (selected.size > 20 * 1024 * 1024 || !selected.size) {
      setFile(null);
      setMessage("Choose a non-empty recording up to 20 MB.");
      return;
    }
    setFile(selected);
    makeRecipe(selected);
  }

  async function record() {
    if (recording) {
      if (recorder.current?.state === "recording") recorder.current.stop();
      return;
    }
    let stream;
    player.current?.pause();
    setBusy(true);
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mic = new MediaRecorder(stream);
      recorder.current = mic;
      const chunks = [];
      mic.ondataavailable = e => { if (e.data.size) chunks.push(e.data); };
      mic.onstop = () => {
        stream.getTracks().forEach(track => track.stop());
        setRecording(false);
        const type = mic.mimeType || chunks[0]?.type || "audio/webm";
        const ext = type.includes("mp4") ? "m4a" : type.includes("ogg") ? "ogg" : "webm";
        selectFile(new File(chunks, "voice-note." + ext, { type }));
      };
      mic.start();
      setFile(null);
      setSeconds(0);
      setRecording(true);
      setMessage("Recording stops automatically after three minutes.");
    } catch {
      stream?.getTracks().forEach(track => track.stop());
      setMessage("Microphone unavailable. Allow microphone access or upload a file.");
    } finally {
      setBusy(false);
    }
  }

  async function makeRecipe(audio) {
    const body = new FormData();
    const controller = new AbortController();
    setRequest(controller);
    body.append("file", audio);
    setBusy(true);
    setMessage("The first recording may take a little longer.");
    try {
      const query = language === "hinglish" ? "language=hi-IN&script=hinglish" : "language=" + language + "&script=original";
      const response = await fetch("/voice-recipe?" + query + "&allow_suggestions=" + suggest, {
        method: "POST", signal: controller.signal, body,
      });
      const card = await response.json();
      if (controller.signal.aborted) return;
      if (!response.ok) {
        setMessage(typeof card.detail === "string" ? card.detail : "Please try another recording.");
        return;
      }
      setMessage("");
      onRecipe(card, audio);
    } catch {
      setMessage(controller.signal.aborted ? "Stopped. Your recording is still here." : "Connection lost. You can try this recording again.");
    } finally {
      setRequest(null);
      setBusy(false);
    }
  }

  return (
    <section className="panel-card audio-panel">
      <div className="panel-heading">
        <h2>Kitchen Audio</h2>
        <select className="step-tag" aria-label="Speech language" value={language}
          onChange={e => setLanguage(e.target.value)} disabled={busy || recording}>
          <option value="hinglish">Hinglish (ABC)</option>
          <option value="hi-IN">Hindi (हिन्दी)</option>
          <option value="en-IN">English</option>
        </select>
      </div>
      {!file && <div className={"voice-art" + (recording ? " is-recording" : "")} aria-hidden="true">
        {[9,18,11,27,42,24,15,35,23,51,30,16,8].map((h,i) =>
          <i key={i} style={{height:h,animationDelay:-i*.12+"s"}}/>)}
        <svg viewBox="0 0 48 48" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round">
          <rect x="17" y="5" width="14" height="25" rx="7"/>
          <path d="M11 22a13 13 0 0 0 26 0M24 35v7M17 42h14"/>
        </svg>
        {[8,16,30,51,23,35,15,24,42,27,11,18,9].map((h,i) =>
          <i key={i} style={{height:h,animationDelay:-i*.16+"s"}}/>)}
      </div>}
      <div className="audio-actions">
        <button ref={recordButton} className={recording ? "btn btn-recording" : "btn btn-primary"}
          disabled={busy} onClick={record}>
          {recording ? "Stop Recording (" + seconds + "s)" : "Record Voice Note"}
        </button>
        <button className="btn btn-secondary" disabled={busy || recording}
          onClick={() => input.current.click()}>Upload Audio</button>
        <input type="file" accept="audio/*,.webm,.m4a" className="hidden-input" ref={input}
          onChange={e => { selectFile(e.target.files?.[0]); e.target.value = ""; }} />
      </div>
      <label className="helper-note">
        <input type="checkbox" checked={suggest} disabled={busy || recording}
          onChange={e => setSuggest(e.target.checked)}/> Suggest missing amounts and steps
      </label>
      <p className="helper-note">Up to 3 minutes and 20 MB. {provider === "local" ? "Audio stays on this device." :
        provider === "mock" ? "Demo mode uses a sample transcript." : "Audio may be sent to a cloud service."}
        {" "}Your words may be processed by cloud services to create your recipe.</p>
      {file && <>
        <p className="audio-meta">{file.name}</p>
        <audio ref={player} controls src={url} aria-label="Recording preview" />
        {!busy && !recording && <button className="btn btn-secondary" onClick={() => makeRecipe(file)}>
          Try this recording again
        </button>}
      </>}
      {request && <CookingDialog voiceRecipe cancel={() => request.abort()} />}
      <div role="status">{message && <p className="status-banner">{message}</p>}</div>
    </section>
  );
}
