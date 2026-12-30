"use strict";
const by=id=>document.getElementById(id);
const names={"both-sides":"Both sides, partial retractions","no-match-to-match":"Unmatched to matched","signed-and-parity":"Signed weights and negative values","distinct-crossings":"Positive membership crossings"};
const supported=[1,2,3,7,64];
const format=rows=>Object.keys(rows).length?Object.entries(rows).sort((a,b)=>Number(a[0])-Number(b[0])).map(([k,v])=>k+": "+(v>0?"+":"")+v).join("\n"):"∅ (empty)";
let selectedStep=0;
const countSteps=data=>data.scenarios.reduce((n,s)=>n+data.moduli.reduce((m,k)=>m+s.moduli[k].weighted.length+s.moduli[k].distinct.length,0),0);
function render(s,n){
  selectedStep=n;
  const mode=by("mode").value, modulus=by("modulus").value, row=s.moduli[modulus][mode][n], batch=s.batches[n];
  by("mode-explanation").textContent=(mode==="distinct"?"Counts each projected value once if its total weight is positive. A magnitude-only change does not change membership.":"Sums signed multiplicities of projected values.")+" Group key = nonnegative remainder modulo "+modulus+".";
  by("title").textContent="Signed input batch · step "+row.step;
  by("left").textContent="key "+batch[0]+" · value "+batch[1]+" · weight "+batch[2];
  by("right").textContent="key "+batch[3]+" · value "+batch[4]+" · weight "+batch[5];
  for(const k of ["join_delta","join_snapshot","group_delta","group_snapshot"])by(k).textContent=format(row[k]);
  Array.from(by("steps").children).forEach((b,i)=>b.setAttribute("aria-pressed",String(i===n)));
}
function choose(s){
  by("steps").replaceChildren();
  s.batches.forEach((_,i)=>{const b=document.createElement("button");b.type="button";b.textContent="Step "+(i+1);b.onclick=()=>render(s,i);by("steps").append(b);});
  render(s,0);
}
function validate(data){
  if(data.schema!=="plinth-join-replay-pages-v3"||!(/^[a-f0-9]{40}$/).test(data.source)||JSON.stringify(data.moduli)!==JSON.stringify(supported)||!Array.isArray(data.scenarios)||!data.scenarios.length)throw Error("wrong schema");
  const seen=new Set();
  for(const s of data.scenarios){
    if(!names[s.id]||seen.has(s.id)||!Array.isArray(s.batches)||!s.batches.length)throw Error("wrong scenario");
    seen.add(s.id);
    for(const k of supported)for(const mode of ["weighted","distinct"]){
      const rows=s.moduli?.[k]?.[mode];
      if(!Array.isArray(rows)||rows.length!==s.batches.length||rows.some((r,i)=>r.step!==i+1||["join_delta","join_snapshot","group_delta","group_snapshot"].some(key=>!r[key]||typeof r[key]!=="object"||Array.isArray(r[key]))))throw Error("wrong receipt");
    }
  }
}
fetch("capture.json").then(r=>{if(!r.ok)throw Error("capture unavailable");return r.json()}).then(data=>{
  validate(data);
  by("source").textContent="Native source "+data.source.slice(0,12)+" · "+countSteps(data)+" verified steps";
  data.scenarios.forEach(s=>{const o=document.createElement("option");o.value=s.id;o.textContent=names[s.id];by("scenario").append(o);});
  data.moduli.forEach(k=>{const o=document.createElement("option");o.value=String(k);o.textContent=k===2?"2 · parity":String(k);by("modulus").append(o);});
  by("modulus").value="2";
  const scenario=()=>data.scenarios.find(s=>s.id===by("scenario").value);
  by("scenario").onchange=()=>choose(scenario());
  by("mode").onchange=()=>render(scenario(),selectedStep);
  by("modulus").onchange=()=>render(scenario(),selectedStep);
  choose(data.scenarios[0]);
  for(const id of ["scenario","mode","modulus"])by(id).disabled=false;
}).catch(()=>{by("source").textContent="Verified receipt unavailable. Refresh to retry.";for(const id of ["scenario","mode","modulus"])by(id).disabled=true;by("steps").replaceChildren();});
