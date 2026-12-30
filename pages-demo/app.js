"use strict";
const by=id=>document.getElementById(id);
const names={"both-sides":"Both sides, partial retractions","no-match-to-match":"Unmatched to matched","signed-and-parity":"Signed weights and parity","distinct-crossings":"Positive membership crossings"};
const format=rows=>Object.keys(rows).length?Object.entries(rows).sort((a,b)=>Number(a[0])-Number(b[0])).map(([k,v])=>k+": "+(v>0?"+":"")+v).join("\n"):"∅ (empty)";
let selectedStep=0;
function render(s,n){
  selectedStep=n;
  const mode=by("mode").value, row=s.modes[mode][n], batch=s.batches[n];
  by("mode-explanation").textContent=mode==="distinct"?"Counts each projected value once if its total weight is positive. A magnitude-only change does not change membership.":"Sums the signed multiplicities of projected values within each parity group.";
  by("title").textContent="Signed input batch · step "+row.step;
  by("left").textContent="key "+batch[0]+" · value "+batch[1]+" · weight "+batch[2];
  by("right").textContent="key "+batch[3]+" · value "+batch[4]+" · weight "+batch[5];
  for(const k of ["join_delta","join_snapshot","group_delta","group_snapshot"])by(k).textContent=format(row[k]);
  Array.from(by("steps").children).forEach((b,i)=>b.setAttribute("aria-pressed",String(i===n)));
}
function choose(s){
  by("steps").replaceChildren();
  s.modes.weighted.forEach((row,i)=>{const b=document.createElement("button");b.type="button";b.textContent="Step "+row.step;b.onclick=()=>render(s,i);by("steps").append(b);});
  render(s,0);
}
fetch("capture.json").then(r=>{if(!r.ok)throw Error("capture unavailable");return r.json()}).then(data=>{
  if(data.schema!=="plinth-join-replay-pages-v2"||!data.scenarios.length)throw Error("wrong schema");
  by("source").textContent="Native source "+data.source.slice(0,12)+" · "+data.scenarios.reduce((n,s)=>n+s.modes.weighted.length+s.modes.distinct.length,0)+" verified steps";
  data.scenarios.forEach(s=>{const o=document.createElement("option");o.value=s.id;o.textContent=names[s.id];by("scenario").append(o);});
  by("scenario").onchange=()=>choose(data.scenarios.find(s=>s.id===by("scenario").value));
  by("mode").onchange=()=>render(data.scenarios.find(s=>s.id===by("scenario").value),selectedStep);
  choose(data.scenarios[0]);
  by("scenario").disabled=false;
  by("mode").disabled=false;
}).catch(()=>{by("source").textContent="Verified receipt unavailable. Refresh to retry.";by("scenario").disabled=true;by("mode").disabled=true;});
