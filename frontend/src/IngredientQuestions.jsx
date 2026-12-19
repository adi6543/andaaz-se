import { useState } from "react";

export default function IngredientQuestions({ questions, transcript, onConfirm, onRecord, disabled }) {
  const [answers, setAnswers] = useState({});
  const chars = Array.from(transcript);
  const complete = questions.every(({ position, mention }) => {
    const answer = answers[position]?.trim();
    return answer && /\p{L}/u.test(answer) && answer.toLowerCase() !== mention.toLowerCase();
  });

  function confirm(event) {
    event.preventDefault();
    if (!complete || disabled) return;
    const edited = [...chars];
    for (const { position, mention } of [...questions].reverse()) {
      edited.splice(position, Array.from(mention).length, answers[position].trim());
    }
    onConfirm(edited.join(""));
  }

  return (
    <form className="review-warning amounts" onSubmit={confirm}>
      <strong role="status">Help me identify {questions.length === 1 ? "one ingredient" : "these ingredients"}.</strong>
      <fieldset disabled={disabled}>
        {questions.map(({ position, mention }, index) => {
          const end = position + Array.from(mention).length;
          return (
            <div className="amount-question" key={position}>
              <label htmlFor={"ingredient-" + position}>
                Which ingredient goes here?
                <span className="ingredient-context">
                  {position > 42 && "…"}{chars.slice(Math.max(0, position - 42), position).join("")}
                  <mark>{mention}</mark>
                  {chars.slice(end, end + 42).join("")}{end + 42 < chars.length && "…"}
                </span>
              </label>
              <input id={"ingredient-" + position} className="ingredient-answer" autoFocus={index === 0}
                placeholder="Ingredient name" maxLength={80} value={answers[position] ?? ""}
                onChange={e => setAnswers({ ...answers, [position]: e.target.value })}/>
            </div>
          );
        })}
        <div className="audio-actions">
          <button className="btn btn-spice" disabled={!complete}>Update transcript</button>
          <button type="button" className="btn btn-secondary" onClick={onRecord}>Record again</button>
        </div>
      </fieldset>
    </form>
  );
}
