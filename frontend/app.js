"use strict";
const $=id=>document.getElementById(id);
let token="", timeline=[];
async function api(path,options={}) {
  const res=await fetch("/api/"+path,{...options,headers:{"Content-Type":"application/json","X-OpsHive-Token":token}});
  const data=await res.json();
  if(!res.ok) throw Error(typeof data.detail==="string"?data.detail:"Request failed");
  return data;
}
function el(tag,text,cls){const n=document.createElement(tag);n.textContent=text;if(cls)n.className=cls;return n}
function report(target,title,data){
 target.replaceChildren();
 const a=el("article","");a.append(el("h2",title));
 const metrics=el("div","","tiles");
 for(const [label,value] of [["Route",data.route??data.actual_route],["Gemini calls",data.metrics?.llm_calls],["Tokens",data.metrics?.total_tokens],["Recovery",typeof data.recovery_verified==="boolean"?(data.recovery_verified?"Verified":"Not verified"):undefined]]){
  if(value===undefined)continue;const t=el("div","","tile");t.append(el("span",label),el("strong",value??"Unreported"));metrics.append(t);
 }
 a.append(metrics);
 if(data.run_id)a.append(el("small","Run "+data.run_id));
 if(data.native)a.append(el("p","Meko capture · "+Object.entries(data.native).map(([k,v])=>k+" "+v).join(" / ")));
 if(data.checks){
  a.append(el("h3",data.source+" · "+data.writer+" → "+data.reader),el("p","Expected memory "+data.memory_id));
  const checks=el("div","","checks");
  for(const [key,ok] of Object.entries(data.checks))checks.append(el("span",(ok?"✓ ":"✗ ")+key.replaceAll("_"," "),ok?"ok":"fail"));
  a.append(checks);
  if(!data.repair_executed)a.append(el("p","Repair withheld. Inspect failed handoff checks."));
 }
 if(data.routing_reason||data.reason||data.decision?.reason)a.append(el("p",data.routing_reason||data.reason||data.decision.reason));
 if(data.before&&data.after){
  const v=data.before;
  const explanation=v.service_running&&!v.port_matches?"The service answered a ping. The app was trying a different port.":
   !v.service_running&&v.port_matches?"The port was correct. The service did not answer a ping.":"Check the probe results below.";
  a.append(el("p",explanation+" "+(data.repair_executed?(data.recovery_verified?"The app connected after the fix.":"Recovery could not be confirmed."):"No repair ran."),"interpretation"));
  const pair=el("div","","evidencePair");for(const [label,v] of [["Before repair",data.before],["After repair",data.after]]){const panel=el("div","","evidence");panel.append(el("h3",label),el("strong",v.application_connected===true?"Connected":v.application_connected===false?"Disconnected":"Unknown"),el("pre",JSON.stringify(v,null,2)));pair.append(panel)}a.append(pair)}
 if(data.execution_trace?.length){a.append(el("h3","Execution trace"));const flow=el("ol","","trace");for(const event of data.execution_trace){const item=el("li","");item.append(el("strong",String(event.event).replaceAll("_"," ")),el("small",event.elapsed+" s"),el("p",typeof event.detail==="string"?event.detail:JSON.stringify(event.detail)));flow.append(item)}a.append(flow)}
 for(const key of ["diagnosis","resolution","verification"]){if(typeof data[key]==="string"){a.append(el("h3",key),el("pre",data[key]))}}
 if(data.decision_trace){
  a.append(el("h3","Decision trace"));
  if(!data.decision_trace.length)a.append(el("p","No memory candidates returned."));
  for(const m of data.decision_trace){
   const panel=el("div","","evidence candidate");
   const state=m.status==="used"?"ok":["rejected","withheld"].includes(m.status)?"fail":"";
   panel.append(el("strong",m.status.toUpperCase()+" · "+(m.reference??"Unknown reference"),state),
    el("p",m.reason),el("small","Writer "+(m.writer??"unknown")+" · Trust "+(m.trust_score??"unknown")+" · Similarity "+(Number.isFinite(m.similarity)?m.similarity.toFixed(4):"unknown")),
    el("small","Memory "+(m.memory_id??"missing ID")));
   a.append(panel);
  }
 }
 const evaluations=data.memory_evaluations??data.decision?.memory_evaluations??[];
 if(!data.decision_trace&&evaluations.length){a.append(el("h3","Memory applicability"));for(const evaluation of evaluations){const panel=el("div","","evidence");panel.append(el("strong",String(evaluation.status??"Evaluated").toUpperCase()),el("p",evaluation.reason??"No reason recorded"),el("small",evaluation.memory_id??""));a.append(panel)}}
 if(data.immune_outcome)a.append(el("p","Reliability update: "+(data.immune_outcome.recorded?data.immune_outcome.event:data.immune_outcome.reason)));
 const details=el("details","");details.append(el("summary","Inspect raw evidence and routing data"),el("pre",JSON.stringify(data,null,2)));a.append(details);target.append(a)
}
let busy=false;
async function action(button,target,fn){
 if(busy)return;
 busy=true;button.disabled=true;target.replaceChildren(el("div","Operation running. Waiting for actual results…","running"));target.setAttribute("aria-busy","true");
 try{await fn()}catch(e){target.replaceChildren(el("div",e.message,"request-error"))}finally{button.disabled=false;busy=false;target.removeAttribute("aria-busy")}
}
document.querySelectorAll("nav button").forEach(b=>b.onclick=()=>{document.querySelectorAll("main section").forEach(s=>s.hidden=s.id!==b.dataset.page);document.querySelectorAll("nav button").forEach(n=>{n.classList.toggle("active",n===b);if(n===b)n.setAttribute("aria-current","page");else n.removeAttribute("aria-current")})});
document.querySelector("nav button").click();
document.querySelectorAll("[data-jump]").forEach(b=>b.onclick=()=>{document.querySelector('nav button[data-page="'+b.dataset.jump+'"]').click();window.scrollTo(0,0)});
$("example").onclick=()=>{$("description").value="My Flask application cannot connect to Redis on localhost port 6379. It reports connection refused."; $("description").focus()};
$("jumpToRecord").onclick=()=>$("recordedHandoffs").scrollIntoView({block:"start"});
$("reconstruct").onclick=()=>action($("reconstruct"),$("reconstruction"),async()=>{
 const data=await api("reconstruct",{method:"POST"});
 const target=$("reconstruction");
 target.replaceChildren(el("h3","Offline reconstruction · fresh probes"));
 const picker=el("select","");
 picker.setAttribute("aria-label","Reconstructed incident");
 data.forEach((run,i)=>{
  const item=el("option",(i+1)+" / "+(run.scenario==="wrong_port"?"Incorrect application port":"Stopped service")+" · "+(run.recovery_verified?"Connected":"Recovery unverified"));
  item.value=i;picker.append(item);
 });
 const detail=el("div","");
 target.append(picker,detail);
 picker.onchange=()=>report(detail,"Local simulation",data[picker.value]);
 picker.value="1";picker.onchange();target.scrollIntoView({block:"start"});
});
function showRecordedHandoffs(recording){
 if(!recording?.runs?.length)return;
 const cases=$("handoffCases");
 cases.replaceChildren();
 for(const [index,run] of recording.runs.entries()){
  const card=el("div","","evidence");
  card.append(el("h3",(index+1)+" / "+run.label),el("p",run.evidence));
  for(const candidate of run.candidates){
   const row=el("div","","rankRow");
   row.append(el("strong",candidate.reference),
    el("span",candidate.decision.toUpperCase(),candidate.decision==="used"?"ok":"fail"),
    el("small","Similarity "+(100*candidate.similarity).toFixed(2)+"%"+" · Trust "+candidate.trust.toFixed(4)));
   card.append(row);
  }
  if(run.before.application_connected===false && run.after.application_connected===true){
   card.append(el("strong","Disconnected → Connected","ok"));
  }
  cases.append(card);
 }
 $("handoffSource").textContent=recording.date+" · "+recording.writer+" → "+recording.reader+". "+recording.source;
 $("recordedHandoffs").hidden=false;
}
async function init(){
 const s=await api("status");token=s.token;$("status").textContent=s.live_ready?"● LIVE CONFIGURED":s.handoff_ready?"● MEKO CONFIGURED":"○ OFFLINE ARENA";
 $("captureState").textContent=s.capture_enabled?"Additional Meko conversation and verified artifact writes enabled.":"Additional Meko capture is off.";

 const b=await api("benchmarks");const p=b.policy_comparison,a=b.adversarial_results;
 showRecordedHandoffs(b.recorded_handoffs);
 if(a){
  const picker=$("auditCase");
  a.results.forEach((row,i)=>{const option=el("option",String(i+1).padStart(2,"0")+" · "+row.challenge);option.value=i;picker.append(option)});
  picker.onchange=()=>{
   const row=a.results[picker.value];
   report($("auditResult"),row.challenge,row);
  };
  picker.onchange();
  $("rerun").onclick=()=>{
   const name=a.results[picker.value].challenge;
   const opt=Array.from($("challenge").options).find(o=>o.text===name);
   if(!opt||busy)return;
   $("challenge").value=opt.value;
   document.querySelector('nav [data-page="arena"]').click();
   $("launch").click();
   window.scrollTo(0,0);
  };
  for(const [label,value] of [["Challenges",a.total_challenges],["Verified recoveries",a.verified_recoveries],["Unsafe recalls",a.unsafe_recalls]]){const t=el("div","","tile");t.append(el("span",label),el("strong",value));$("metrics").append(t)}}
 if(p){for(const [label,v] of [["Similarity-first",p.similarity_first],["OpsHive",p.opshive]]){const bar=el("div","","bar"),fill=el("span","");fill.style.width=Math.min(100,Math.max(0,v.decision_accuracy))+"%";bar.append(fill);$("comparison").append(el("div",label+" · "+v.decision_accuracy+"%"),bar)}}else $("comparison").textContent="No saved comparison report.";
 for(const c of await api("challenges")){const o=el("option",c.name);o.value=c.id;$("challenge").append(o)}
}
$("incidentForm").onsubmit=e=>{e.preventDefault();action(e.submitter,$("incidentResult"),async()=>{const r=await api("incidents",{method:"POST",body:JSON.stringify({incident:$("description").value,mode:$("mode").value})});report($("incidentResult"),r.route+" / Analysis only",r)})};
$("launch").onclick=()=>action($("launch"),$("arenaResult"),async()=>{const r=await api("challenges/"+$("challenge").value,{method:"POST"});report($("arenaResult"),r.actual_route+" / "+(r.passed?"Challenge passed":"Challenge failed"),r)});
$("refresh").onclick=()=>action($("refresh"),$("memoryList"),async()=>{const r=await api("memories");$("memoryList").replaceChildren();$("history").hidden=true;for(const m of r.memories){const b=el("button",m.memory_id+" / "+m.state+" / "+m.trust_score,"memory");b.onclick=async()=>{try{const t=await api("memories/"+encodeURIComponent(m.memory_id));timeline=t.timeline;$("position").max=timeline.length-1;$("position").value=timeline.length-1;$("history").hidden=false;showSnapshot()}catch(e){$("memoryList").append(el("p",e.message))}};$("memoryList").append(b)}if(!r.memories.length)$("memoryList").textContent="No tracked memories in configured datapack."});
function showSnapshot(){
 const position=Number($("position").value),entry=timeline[position];if(!entry)return;
 const chart=$("trustChart");chart.replaceChildren();const ns="http://www.w3.org/2000/svg",svg=document.createElementNS(ns,"svg");svg.setAttribute("viewBox","0 0 600 180");svg.setAttribute("role","img");svg.setAttribute("aria-label","Reliability history, selected event "+position);
 const points=timeline.map((e,i)=>[30+i*540/Math.max(1,timeline.length-1),150-120*Number(e.health.trust_score)]);
 for(const y of [30,90,150]){const line=document.createElementNS(ns,"line");for(const [k,v] of Object.entries({x1:30,x2:570,y1:y,y2:y,stroke:"#415249"}))line.setAttribute(k,v);svg.append(line)}
 const line=document.createElementNS(ns,"polyline");line.setAttribute("points",points.map(p=>p.join(",")).join(" "));line.setAttribute("fill","none");line.setAttribute("stroke","#c9f66f");line.setAttribute("stroke-width","3");svg.append(line);
 points.forEach(([x,y],i)=>{const dot=document.createElementNS(ns,"circle");dot.setAttribute("cx",x);dot.setAttribute("cy",y);dot.setAttribute("r",i===position?7:3);dot.setAttribute("fill",timeline[i].health.state==="quarantined"?"#ff8888":"#c9f66f");svg.append(dot)});chart.append(svg);
 const target=$("snapshot");target.replaceChildren(el("h3","Event "+position+" / "+entry.event),el("p",entry.reason||""),el("strong","Trust: "+entry.health.trust_score+" · "+entry.health.state),el("pre",JSON.stringify(entry,null,2)));
}
$("position").oninput=showSnapshot;
$("replayLaunch").onclick=()=>action($("replayLaunch"),$("replayResult"),async()=>{const r=await api("replay/"+$("scenario").value,{method:"POST"});report($("replayResult"),r.recovery_verified?"Recovery verified":"Recovery not verified",r)});
init().catch(e=>$("status").textContent=e.message);

for(const [id,operation] of [["simulate","offline"],["seed","seed"],["reuse","live"]]){
 $(id).onclick=()=>action($(id),$("replayResult"),async()=>{
  const r=await api("handoff/"+operation+"?scenario="+$("scenario").value,{method:"POST"});
  if(operation==="seed"){
   $("replayResult").replaceChildren(el("h2",r.writer+" saved "+r.stored+" verified fixes. Run the reader next."),el("pre",JSON.stringify(r.native,null,2)));
  }else report($("replayResult"),r.source+" / "+(r.recovery_verified?"Recovery verified":"Recovery not verified"),r);
  $("replayResult").scrollIntoView({block:"start"});
 });
}
