import { useEffect, useRef, useState } from "react";

export default function Handi() {
  const [stirring, setStirring] = useState(false);
  const timer = useRef(null);
  useEffect(() => () => clearTimeout(timer.current), []);

  function stir() {
    clearTimeout(timer.current);
    setStirring(true);
    timer.current = setTimeout(() => setStirring(false), 3200);
  }

  return (
    <button type="button" aria-label="Stir the handi" title="Give it a stir"
      className={"handi" + (stirring ? " stirring" : "")}
      onPointerEnter={event => { if (event.pointerType === "mouse") stir(); }}
      onClick={stir}>
      <svg viewBox="0 0 372 236" aria-hidden="true">
        <defs>
          <linearGradient id="clay">
            <stop stopColor="#9b3515"/><stop offset=".26" stopColor="#e97839"/>
            <stop offset=".6" stopColor="#c94b21"/><stop offset="1" stopColor="#832916"/>
          </linearGradient>
          <linearGradient id="paint">
            <stop stopColor="#163f38"/><stop offset=".32" stopColor="#3e8070"/>
            <stop offset="1" stopColor="#143f39"/>
          </linearGradient>
        </defs>
        <circle cx="181" cy="121" r="106" fill="#f8dda5"/>
        <circle cx="181" cy="121" r="113" fill="none" stroke="#cc843b" strokeWidth="2" strokeDasharray="2 7"/>
        <ellipse cx="185" cy="216" rx="134" ry="10" fill="#853819" opacity=".15"/>
        <g fill="none" stroke="#56703e" strokeWidth="3" strokeLinecap="round">
          <path d="M111 188Q58 171 31 117M266 190Q319 170 336 113"/>
        </g>
        {[false,true].map(right => <g key={String(right)} transform={right ? "translate(369 0) scale(-1 1)" : ""}>
          <path fill="#617c38" d="M41 135Q18 129 19 103Q42 109 41 135M56 154Q30 158 15 136Q39 132 56 154M75 171Q45 186 29 162Q54 155 75 171"/>
          <path fill="#395f37" d="M54 151Q40 126 55 113Q69 127 54 151M72 168Q54 142 73 130Q85 149 72 168"/>
        </g>)}
        <g className="glints" fill="#df8a19">
          {[[69,68,1],[105,37,.56],[302,82,.8],[325,59,.5]].map(([x,y,k]) =>
            <path key={x} transform={`translate(${x} ${y}) scale(${k})`} d="M0-16Q2-2 12 0Q2 2 0 16Q-2 2-12 0Q-2-2 0-16"/>)}
        </g>
        {[0,1,2].map(i => <path key={i} className="wisp" style={{animationDelay:-i*.8+"s"}}
          d={`M${133+29*i} 94c-21-25 24-25 0-56`} stroke="#fffdf0" strokeWidth="8" strokeLinecap="round" fill="none"/>)}
        <path d="M99 94L106 117C50 146 103 216 153 218H215C263 216 314 147 259 117L269 94Z" fill="url(#clay)"/>
        <path d="M90 139Q183 174 275 139Q280 155 269 172Q184 203 97 172Q86 154 90 139" fill="url(#paint)" stroke="#ffcf81" strokeWidth="3"/>
        {[-3,-2,-1,0,1,2,3].map(n =>
          <g key={n} transform={`translate(${183+n*25} ${174-n*n*1.32}) rotate(${-n*6})`}>
            <path d="M0-10Q9-2 0 9Q-9-2 0-10M0 9Q-10 9-10-3Q-2 0 0 9M0 9Q10 9 10-3Q2 0 0 9" fill="#ffe2a2"/>
            <circle cy="1" r="2.4" fill="#e47e27"/>
          </g>)}
        <path d="M117 191Q184 212 250 191M104 124Q184 150 262 124" stroke="#ffb360" strokeWidth="3" fill="none"/>
        <ellipse cx="184" cy="101" rx="91" ry="24" fill="#8b3018"/>
        <ellipse cx="184" cy="96" rx="90" ry="24" fill="#642517" stroke="#dd6430" strokeWidth="7"/>
        <ellipse cx="184" cy="101" rx="80" ry="18" fill="#f1a31a"/>
        <g transform="translate(184 101) scale(1 .23)">
          <g className="masala">
            <path d="M-68 0A68 68 0 0 1 54-41M60 25A65 65 0 0 1-42 48" stroke="#ffe492" strokeWidth="7" fill="none"/>
            {[0,90,180,270].map(a => <g key={a} transform={`rotate(${a})`}>
              <ellipse cx="48" cy="5" rx="10" ry="18" fill="#c63c17"/>
              <path d="M16-49Q54-55 36-12Q10-19 16-49" fill="#4c8130"/>
            </g>)}
          </g>
        </g>
        <g className="wooden-spoon">
          <path d="M184 101L284 18" stroke="#723516" strokeWidth="16" strokeLinecap="round"/>
          <path d="M184 97L282 16" stroke="#bc6830" strokeWidth="9" strokeLinecap="round"/>
          <path d="M161 104Q172 78 201 88Q213 113 161 104" fill="#8b451c"/>
          <circle cx="284" cy="18" r="3" fill="#ffe4bb"/>
        </g>
        <path d="M99 100Q184 138 269 100" stroke="#fa9350" strokeWidth="5" fill="none"/>
      </svg>
    </button>
  );
}
