import { useState } from "react";

export default function TranscriptReview({ result, apply, dismiss }) {
  const [answers, setAnswers] = useState({});
  const { suggested, questions, provider } = result;
  const chars = Array.from(suggested);
  const complete = questions.every(q => answers[q.position]?.trim());

  function submit(event) {
    event.preventDefault();
    if (!complete) return;
    const corrected = [...chars];
    for (const { position, mention } of [...questions].reverse()) {
      corrected.splice(position, Array.from(mention).length, answers[position].trim());
    }
    apply(corrected.join(""));
  }

  let cursor = 0;
  return <form className="guide transcript-review" onSubmit={submit}>
    <h3 className="section-label">{provider === "bedrock" ? "Amazon Bedrock review" : "Local spelling review"}</h3>
    {provider === "local-fallback" && <p role="status">Bedrock was unavailable. Please check the entire transcript.</p>}
    <p>Compare this draft with your original above. Check amounts and cooking times.</p>
    <p className="review-draft" lang="hi-Latn">
      {questions.map(({ position, mention }, i) => {
        const before = chars.slice(cursor, position).join("");
        cursor = position + Array.from(mention).length;
        return <span key={position}>{before}<mark>{answers[position]?.trim() || mention} [{i+1}]</mark></span>;
      })}
      {chars.slice(cursor).join("")}
    </p>
    {questions.length > 0 && <strong>What did you say in the highlighted parts?</strong>}
    {questions.map(({ position, mention, choices }, i) => <div className="amount-question" key={position}>
      <label htmlFor={"phrase-" + position}>{i+1}. {choices && "Which amount did you mean? "}“{mention}”</label>
      {choices?.map((choice, index) => <button key={index} type="button"
        className={answers[position] === choice ? "btn btn-primary" : "btn btn-secondary"}
        aria-pressed={answers[position] === choice}
        onClick={() => setAnswers({ ...answers, [position]: choice })}>{choice}</button>)}
      <input id={"phrase-" + position} className="ingredient-answer"
        placeholder={choices ? "Or enter the correct amount" : "Enter the intended words"}
        maxLength={200} value={answers[position] ?? ""}
        onChange={e => setAnswers({ ...answers, [position]: e.target.value })}/>
    </div>)}
    <div className="audio-actions">
      <button className="btn btn-spice" disabled={!complete}>Use reviewed text</button>
      <button type="button" className="btn btn-secondary" onClick={dismiss}>Keep original</button>
    </div>
  </form>;
}
