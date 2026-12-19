import { useState } from "react";

export default function RecipeEditor({ recipe, onCancel, onSave }) {
  const [draft, setDraft] = useState(recipe);
  const [steps, setSteps] = useState(recipe.steps.join("\n"));
  const method = steps.split("\n").map(line => line.trim()).filter(Boolean);
  const valid = draft.title.trim() && method.length && draft.ingredients.every(item => item.name.trim());

  function change(index, key, value) {
    setDraft(prev => ({
      ...prev,
      ingredients: prev.ingredients.map((item, i) => i === index ? { ...item, [key]: value, estimated: false, optional: false } : item),
    }));
  }

  function submit(event) {
    event.preventDefault();
    if (!valid) return;
    onSave({
      ...draft,
      title: draft.title.trim(),
      cooking_time: draft.cooking_time.trim() || "Not specified",
      steps: method,
      edited: true,
    });
  }

  return <form className="recipe-editor" onSubmit={submit}>
    <label>Dish name<input value={draft.title} onChange={e => setDraft({...draft, title:e.target.value})}/></label>
    <label>Cooking time<input value={draft.cooking_time} onChange={e => setDraft({...draft, cooking_time:e.target.value})}/></label>
    <h3 className="section-label">Ingredients</h3>
    <div className="edit-row" aria-hidden="true"><span>Amount</span><span>Unit</span><span>Ingredient</span></div>
    {draft.ingredients.map((item, i) => <div key={i} className="edit-row">
      <input aria-label={`Amount ${i+1}`} placeholder="½" value={item.quantity} onChange={e => change(i, "quantity", e.target.value)}/>
      <input aria-label={`Unit ${i+1}`} placeholder="cup" value={item.unit} onChange={e => change(i, "unit", e.target.value)}/>
      <input aria-label={`Ingredient ${i+1}`} value={item.name} onChange={e => change(i, "name", e.target.value)}/>
      <button type="button" aria-label={`Remove ingredient ${i+1}`} disabled={draft.ingredients.length === 1}
        onClick={() => setDraft({...draft, ingredients:draft.ingredients.filter((_, n) => n !== i)})}>×</button>
    </div>)}
    <button type="button" className="step-tag" onClick={() => setDraft({...draft,
      ingredients:[...draft.ingredients, {name:"", quantity:"", unit:""}]})}>+ Add ingredient</button>
    <label>Method · one step per line
      <textarea rows={6} value={steps} onChange={e => setSteps(e.target.value)}/>
    </label>
    <p className="helper-note">Check amounts in the steps too. Saving resets your checklist. Print or save a PDF to keep a copy.</p>
    <div className="audio-actions">
      <button className="btn btn-spice" disabled={!valid}>Save changes</button>
      <button type="button" className="btn btn-secondary" onClick={onCancel}>Cancel</button>
    </div>
  </form>;
}
