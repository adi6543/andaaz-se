import { CookAlong } from "./Kitchen";
import Handi from "./Handi";
import { useEffect, useLayoutEffect, useRef, useState } from "react";
import AudioPanel from "./AudioPanel";
import { ingredientEmoji } from "./ingredientEmoji";

function ingredientAmount({ quantity, unit }) {
  const measure = unit.trim();
  if (/^(not specified|n\/a|unit)$/i.test(measure) ||
      (/^(as needed|to taste)$/i.test(measure) && /^(a pinch|a little|to taste|as needed)$/i.test(quantity.trim()))) {
    return quantity;
  }
  const countable = /^(cup|tablespoon|teaspoon|spoon)s?$/i.exec(measure);
  const displayUnit = countable && Number(quantity) > 0
    ? countable[1] + (Number(quantity) > 1 ? "s" : "") : measure;
  return [quantity, displayUnit].join(" ").trim();
}

function VoiceReplay({ recording }) {
  const player = useRef(null);
  useEffect(() => {
    if (!recording) return;
    const audio = player.current;
    const url = URL.createObjectURL(recording);
    audio.src = url;
    return () => {
      audio.pause();
      URL.revokeObjectURL(url);
    };
  }, [recording]);

  return (
    <details className="compare" onToggle={e => {
      if (!e.currentTarget.open) player.current?.pause();
    }}>
      <summary>Replay voice note</summary>
      <audio ref={player} controls preload="none" aria-label="Replay original voice note" />
    </details>
  );
}

export default function App() {
  const [busy, setBusy] = useState(false);
  const [recording, setRecording] = useState(false);
  const [collapsed, setCollapsed] = useState(false);
  const [recipe, setRecipe] = useState(null);
  const [edition, setEdition] = useState(0);
  const [view, setView] = useState("ingredients");
  const [checkedIngredients, setCheckedIngredients] = useState({});
  const ready = Object.values(checkedIngredients).filter(Boolean).length;
  const title = useRef(null);
  const recordButton = useRef(null);

  useLayoutEffect(() => {
    if (collapsed) {
      title.current?.focus({ preventScroll: true });
      window.scrollTo({ top: 0, behavior: "instant" });
    }
  }, [collapsed]);

  function showCard(card, recording) {
    setRecipe({ ...card, recording });
    setEdition(n => n + 1);
    setView("ingredients");
    setCheckedIngredients({});
    setCollapsed(true);
  }

  function recordAgain() {
    setCollapsed(false);
    recordButton.current?.click();
    requestAnimationFrame(() => recordButton.current?.scrollIntoView({ block: "center" }));
  }

  const toggleIngredient = (index) => {
    setCheckedIngredients((prev) => ({ ...prev, [index]: !prev[index] }));
  };

  return (
    <div className={"page-shell" + (collapsed ? " recipe-focus" : "")}>
      <header className="hero-header">
        <div>
          <span className="brand-pill">Rasoi Studio</span>
          <h1 className="hero-title">Andaaz <em>Se</em></h1>
          <p className="hero-subtitle">
            Record or upload a voice note. Your recipe card will appear automatically.
          </p>
        </div>
        <Handi />
        {recipe && <button className="source-toggle" type="button" aria-expanded={!collapsed}
          aria-controls="recipe-inputs" disabled={busy || recording}
          onClick={() => setCollapsed(!collapsed)}>
          {collapsed ? "New voice note" : "Back to recipe"}
          <span aria-hidden="true">{collapsed ? "＋" : "−"}</span>
        </button>}
      </header>

      <main>
        <div id="recipe-inputs" hidden={collapsed}>
          <AudioPanel busy={busy} setBusy={setBusy} recordButton={recordButton}
            recording={recording} setRecording={setRecording} hidden={collapsed} onRecipe={showCard} />
        </div>

        {recipe && collapsed && <section key={edition} aria-label={recipe.title} className="panel-card recipe-card served">
          <div className="recipe-header">
            <div>
              <span className="step-tag" style={{ marginBottom: "0.45rem", display: "inline-block" }}>
                {recipe.suggested_recipe ? "Suggested recipe" : !recipe.steps.length || recipe.notes?.length > 0 || ["local-fallback", "mock"].includes(recipe.provider) ? "Recipe draft" : "Your recipe"}
                {recipe.provider === "bedrock" && " · Amazon Bedrock"}
                {recipe.provider === "local-fallback" && " · Local fallback"}
                {recipe.provider === "mock" && " · Offline"}
                {recipe.provider === "ollama" && " · Ollama"}
              </span>
              <h2 ref={title} tabIndex={-1} className="recipe-title">{recipe.title}</h2>
            </div>
            <div className="card-tools">
              {!/^(not specified|unknown|n\/a)$/i.test(recipe.cooking_time.trim()) &&
                <span className="time-badge">⏱ {recipe.cooking_time}</span>}
              {recipe.steps.length > 0 && <CookAlong recipe={recipe} prepared={ready === recipe.ingredients.length}/>}
            </div>
          </div>
          {recipe.notes?.map((note, index) => <p key={index} className="helper-note draft-warning">{note}</p>)}
          {!recipe.steps.length && <aside className="review-warning">
            <strong>Only ingredients came through.</strong>
            <p>Record the cooking steps along with the ingredients for a complete recipe.</p>
            <button className="btn btn-primary" disabled={busy || recording} onClick={recordAgain}>Record again</button>
          </aside>}
          {recipe.provider === "local-fallback" && recipe.steps.length > 0 && <p className="helper-note draft-warning">Made offline. Some details may be missing.</p>}
          <div>
          {recipe.steps.length > 0 && <div className="recipe-switch" role="group" aria-label="Recipe sections">
            <button aria-pressed={view === "ingredients"} onClick={() => setView("ingredients")}>Ingredients · {recipe.ingredients.length}</button>
            <button aria-pressed={view === "method"} onClick={() => setView("method")}>Method · {recipe.steps.length}</button>
          </div>}
          <div className="recipe-columns" data-view={view}>
          <section className="ingredient-column">
          <div className="prep">
            <h3 className="section-label">Ingredients</h3>
            <span aria-live="polite"><span className="roll" key={ready}>{ready === recipe.ingredients.length ? "All set to cook!" : ready + " of " + recipe.ingredients.length + " ready"}</span></span>
          </div>
          <progress className="prep-meter" aria-label="Ingredients ready" max={recipe.ingredients.length} value={ready}/>
          {recipe.chai_tip && <p className="guide">{recipe.chai_tip}</p>}
          <ul className="ingredients-list">
            {recipe.ingredients.map((item, idx) => {
              const isChecked = !!checkedIngredients[idx];
              const emoji = ingredientEmoji(item.name);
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
                    {emoji && <span className="food-emoji" aria-hidden="true">{emoji}</span>}
                    <span>
                      <span key={item.quantity} className="qty-pill roll">
                        {ingredientAmount(item)}
                      </span>{" "}
                      {item.name}
                      {item.estimated && <small className="estimate">{item.optional ? "Suggested" : "Estimated"}{/^sugar$/i.test(item.name) && " · to taste"}</small>}
                    </span>
                  </label>
                </li>
              );
            })}
          </ul>
          </section>
          {recipe.steps.length > 0 && <section className="method-column">
          <h3 className="section-label">Method</h3>
          <ol className="steps-list">
            {recipe.steps.map((step, idx) => (
              <li key={idx}>{step}</li>
            ))}
          </ol>
          </section>}
          </div>
          <div className="card-footer">
          <VoiceReplay recording={recipe.recording} />
          <button className="btn btn-secondary print-button" onClick={() => window.print()}>
            Print or save PDF
          </button>
          </div>
          </div>
        </section>}
      </main>
    </div>
  );
}
