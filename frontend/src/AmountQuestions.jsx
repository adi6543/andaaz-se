import { useState } from "react";
import { ingredientEmoji } from "./ingredientEmoji";

const units = ["cup", "ml", "tsp", "tbsp", "g", "kg", "litre", "glass", "katori"];

function validAmount(value) {
  return /^(?:\d+(?:\.\d+)?|\d+\/[1-9]\d*)$/.test(value) && parseFloat(value) > 0;
}

export default function AmountQuestions({ questions, transcript, onConfirm, onRecord, disabled }) {
  const [answers, setAnswers] = useState({});
  const complete = questions.every(q => validAmount(answers[q.ingredient]?.amount?.trim() || ""));

  function setAnswer(name, key, value) {
    setAnswers(prev => ({ ...prev, [name]: { ...prev[name], [key]: value } }));
  }

  function confirm(event) {
    event.preventDefault();
    if (!complete) return;
    // The backend counts Unicode code points. Insert from right to left to retain offsets.
    const text = Array.from(transcript);
    for (const q of [...questions].reverse()) {
      const answer = answers[q.ingredient];
      const unit = answer.unit ?? (q.countable ? "" : "cup");
      const amount = answer.amount.trim();
      text.splice(q.position, 0, unit ? amount + " " + unit + " " : amount + " ");
    }
    onConfirm(text.join(""));
  }

  return (
    <form className="review-warning amounts" onSubmit={confirm}>
      <strong role="status">I missed {questions.length === 1 ? "an amount" : "a few amounts"}.</strong>
      <fieldset disabled={disabled}>
        {questions.map(q => (
          <div className="amount-question" key={q.ingredient}>
            <label htmlFor={"amount-" + q.position}>
              <span aria-hidden="true">{ingredientEmoji(q.ingredient)}</span>{" "}
              How {q.countable ? "many" : "much"} {q.ingredient} should be added?
            </label>
            <input id={"amount-" + q.position} placeholder="e.g. 1/2" autoComplete="off"
              value={answers[q.ingredient]?.amount ?? ""} maxLength={12}
              onChange={e => setAnswer(q.ingredient, "amount", e.target.value)}/>
            <select aria-label={"Unit for " + q.ingredient}
              value={answers[q.ingredient]?.unit ?? (q.countable ? "" : "cup")}
              onChange={e => setAnswer(q.ingredient, "unit", e.target.value)}>
              {q.countable && <option value="">pieces</option>}
              {units.map(unit => <option key={unit}>{unit}</option>)}
            </select>
          </div>
        ))}
        <p className="helper-note">Enter a number or fraction, or correct the transcript above.</p>
        <div className="audio-actions">
          <button type="submit" className="btn btn-spice" disabled={!complete}>Add to transcript</button>
          <button type="button" className="btn btn-secondary" onClick={onRecord}>Record again</button>
        </div>
      </fieldset>
    </form>
  );
}
