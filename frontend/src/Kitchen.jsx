import { useEffect, useId, useRef, useState } from "react";

function Spice({ kind }) {
  switch (kind) {
    case "leaf":
      return <><path fill="#579438" d="M-15 10Q-17-14 15-13Q14 13-15 10Z" /><path d="M-16 12L9-8M-4 2V-6M0-1L8 0" stroke="#d3e580" strokeWidth="2" fill="none" /></>;
    case "chilli":
      return <><path d="M-21 7Q-4 9 6-6C15-16 22-4 14 3Q-2 17-21 7" fill="#e34224"/><path d="M8-8L16-3Q15-9 23-12" stroke="#477434" strokeWidth="4" fill="none"/></>;
    case "ginger":
      return <><path d="M-15 0Q-19-10-7-9L-2-7Q0-18 8-13L8-7Q21-8 16 3L5 5Q4 17-6 10L-6 4Z" fill="#dd9325"/><path d="M-10-5L-8 0M3-10L5-6M10-3L12 1" stroke="#ffe3a0" strokeWidth="3"/></>;
    case "onion":
      return <><path d="M-15-4a15 15 0 0 0 30 0Z" fill="#f3c6db" stroke="#943555" strokeWidth="3"/><path d="M-9-4a9 9 0 0 0 18 0" fill="none" stroke="#c46289" strokeWidth="3"/></>;
    default:
      return <><path d="M-13-6L0-13L14-6V8L0 15L-13 8Z" fill="#f0a534"/><path d="M-13-6L0-13L14-6L0 1Z" fill="#ffe392"/><path d="M0 1L14-6V8L0 15Z" fill="#dc6420"/></>;
  }
}

export function Kadhai({ tea = false, active = false }) {
  const id = useId();
  const spices = tea ? ["leaf", "ginger", "leaf", "ginger"] : ["chilli", "cube", "leaf", "onion"];
  return (
    <svg aria-hidden="true" className={active ? "kadhai simmer" : "kadhai"} viewBox="0 0 360 245">
      <defs>
        <linearGradient id={id + "pan"} x2="1" y2=".3">
          <stop stopColor="#193a37"/><stop offset=".33" stopColor="#36786b"/><stop offset=".82" stopColor="#194c45"/><stop offset="1" stopColor="#102d2a"/>
        </linearGradient>
        <linearGradient id={id + "rim"}>
          <stop stopColor="#aa4b20"/><stop offset=".35" stopColor="#ffc274"/><stop offset=".7" stopColor="#d37334"/><stop offset="1" stopColor="#963815"/>
        </linearGradient>
      </defs>
      <circle cx="180" cy="128" r="102" fill="#f7dfaf"/>
      <circle cx="180" cy="128" r="112" fill="none" stroke="#d68a40" strokeDasharray="2 8" strokeWidth="2"/>
      <ellipse cx="180" cy="226" rx="124" ry="8" fill="#784510" opacity=".15"/>
      <rect x="95" y="211" width="170" height="15" rx="7" fill="#422e24"/>
      {[118,149,180,211,242].map((x,i) => <g key={x} transform={`translate(${x} 215)`}>
        <g className="flame" style={{animationDelay: -i * .19 + "s"}}>
          <path fill="#db431c" d="M0 0Q-19-2-5-24L-3-15L4-34Q23-2 0 0"/>
          <path fill="#ffcc46" d="M0 0Q-9-2 1-17Q10-1 0 0"/>
        </g>
      </g>)}
      <path d="M91 149C44 151 29 92 60 111L87 131M269 149C316 151 331 92 300 111L273 131" fill="none" stroke="#293731" strokeWidth="10"/>
      <ellipse cx="180" cy="130" rx="110" ry="23" fill="#42241b" stroke={`url(#${id}rim)`} strokeWidth="6"/>
      <ellipse cx="180" cy="137" rx="102" ry="17" fill={tea ? "#bc743c" : "#eb8223"}/>
      {[0,1,2].map(i => <path key={i} className="steam" style={{animationDelay: -i * .68 + "s"}} d={`M${148+i*32} 112c-22-22 22-23 0-48`} stroke="#fffdf1" strokeWidth="7" strokeLinecap="round" fill="none"/>)}
      {spices.map((kind,i) => <g key={i} transform={`translate(${[100,141,211,254][i]} ${[86,45,58,90][i]})`}>
        <g className="toss" style={{"--dx": [49,23,-18,-40][i]+"px","--dy":[54,96,82,49][i]+"px",animationDelay:i*.38+"s"}}>
          <Spice kind={kind}/>
        </g>
      </g>)}
      <g className="ladle">
        <path d="M178 145L261 34" stroke="#88401d" strokeWidth="12" strokeLinecap="round"/>
        <path d="M185 130L258 33" stroke="#e49a56" strokeWidth="4" strokeLinecap="round"/>
        <ellipse cx="179" cy="141" rx="21" ry="13" transform="rotate(-25 179 141)" fill="#a05127"/>
      </g>
      {[115,139,192,217,235].map((x,i) => <circle key={x} className="bubble" style={{animationDelay: -i*.31+"s"}} cx={x} cy="136" r={i%2 ? 4 : 6} fill="#ffe6a6"/>)}
      <path d="M70 130Q180 172 290 130C277 228 83 228 70 130Z" fill={`url(#${id}pan)`}/>
      <path d="M70 130Q180 172 290 130" fill="none" stroke={`url(#${id}rim)`} strokeWidth="7" strokeLinecap="round"/>
      <path d="M96 155Q180 183 264 155M114 178Q180 199 246 178" fill="none" stroke="#f9c984" strokeWidth="1.6"/>
      {[-3,-2,-1,0,1,2,3].map(i => <path key={i} transform={`translate(${180+i*19} ${178-i*i*1.1}) rotate(${-i*5})`} fill="#f9c984" d="M0-6L5 0L0 6L-5 0Z"/>)}
    </svg>
  );
}

export function CookingDialog({ listening = false, voiceRecipe = false, tea, cancel }) {
  const [seconds, setSeconds] = useState(0);
  useEffect(() => {
    const start = Date.now();
    const clock = setInterval(() => setSeconds(Math.floor((Date.now() - start) / 1000)), 1000);
    return () => clearInterval(clock);
  }, []);
  const title = voiceRecipe ? "Turning your voice note into a recipe…" : listening ? "Listening to your voice note" : tea ? "Chai ban rahi hai…" : "Kuch pak raha hai…";
  return (
    <aside className="inline-cooking" aria-label={title}>
      {listening ? <div className="listening" aria-hidden="true">
        {[12,26,44,24,52,82,48,92,63,29,56,39,21,33,13].map((h,i) =>
          <i key={i} style={{height:h, animationDelay:-i*.18+"s"}}/>)}
      </div> : <Kadhai active tea={tea}/>}
      <div>
        <p className="kitchen-label">{listening ? "Voice to text" : "Andaaz Se"} · <span role="timer">
          <span key={seconds} className="roll">{seconds}</span>s</span>
        </p>
        <h2>{title}</h2>
        <button type="button" className="btn btn-secondary" onClick={cancel}>Stop waiting</button>
      </div>
    </aside>
  );
}

export function CookAlong({ recipe, prepared }) {
  const dialog = useRef(null);
  const [step, setStep] = useState(0);
  const done = step === recipe.steps.length;
  const tea = /\b(tea|chai)\b|चाय/i.test(recipe.title);
  return (
    <div className="cook-along">
      {prepared && <div className="ready-scene">
        <Kadhai tea={tea} active/>
        <strong>Sab taiyaar hai!<br/>Let’s cook.</strong>
      </div>}
      <button className={"btn btn-spice" + (prepared ? " all-ready" : "")}
        onClick={() => dialog.current.showModal()}>
        {step > 0 && !done ? "Resume cooking" : "Cook along"} →
      </button>
      <dialog className="cooking instructions" ref={dialog} aria-label={recipe.title}>
        <button className="dismiss" aria-label="Close cooking steps" onClick={() => dialog.current.close()}>×</button>
        <p className="kitchen-label">{recipe.title}</p>
        <progress className="prep-meter" max={recipe.steps.length} value={done ? step : step + 1} aria-label="Recipe progress"/>
        <div aria-live="polite" aria-atomic="true">
          {done ? <>
            <Kadhai tea={tea}/>
            <h2>{tea ? "Chai taiyaar hai!" : "Time to serve!"}</h2>
          </> : <>
            <p>Step {step + 1} of {recipe.steps.length}</p>
            <h2 key={step}>{recipe.steps[step]}</h2>
          </>}
        </div>
        <div className="step-controls">
          <button className="btn btn-secondary" disabled={!step} onClick={() => setStep(step - 1)}>Back</button>
          <button className="btn btn-spice" onClick={() => {
            if (done) dialog.current.close();
            setStep(done ? 0 : step + 1);
          }}>{done ? "Done" : step === recipe.steps.length - 1 ? "Finish" : "Next step"}</button>
        </div>
      </dialog>
    </div>
  );
}
