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
function report(target,title,data){target.replaceChildren();const a=el("article","");a.append(el("h2",title),el("pre",JSON.stringify(data,null,2)));target.append(a)}
async function action(button,target,fn){button.disabled=true;target.textContent="Running…";try{await fn()}catch(e){target.textContent=e.message}finally{button.disabled=false}}
document.querySelectorAll("nav button").forEach(b=>b.onclick=()=>{document.querySelectorAll("main section").forEach(s=>s.hidden=s.id!==b.dataset.page);document.querySelectorAll("nav button").forEach(n=>n.classList.toggle("active",n===b))});
document.querySelector("nav button").click();
async function init(){
 const s=await api("status");token=s.token;$("status").textContent=s.live_ready?"● LIVE CONFIGURED":"○ OFFLINE ARENA";
 const b=await api("benchmarks");const p=b.policy_comparison,a=b.adversarial_results;
 if(a){for(const [label,value] of [["Challenges",a.total_challenges],["Verified recoveries",a.verified_recoveries],["Unsafe recalls",a.unsafe_recalls]]){const t=el("div","","tile");t.append(el("span",label),el("strong",value));$("metrics").append(t)}}
 if(p){for(const [label,v] of [["Similarity-first",p.similarity_first],["OpsHive",p.opshive]]){const bar=el("div","","bar"),fill=el("span","");fill.style.width=Math.min(100,Math.max(0,v.decision_accuracy))+"%";bar.append(fill);$("comparison").append(el("div",label+" · "+v.decision_accuracy+"%"),bar)}}else $("comparison").textContent="No saved comparison report.";
 for(const c of await api("challenges")){const o=el("option",c.name);o.value=c.id;$("challenge").append(o)}
}
$("incidentForm").onsubmit=e=>{e.preventDefault();action(e.submitter,$("incidentResult"),async()=>{const r=await api("incidents",{method:"POST",body:JSON.stringify({incident:$("description").value,mode:$("mode").value})});report($("incidentResult"),r.route+" / Analysis only",r)})};
$("launch").onclick=()=>action($("launch"),$("arenaResult"),async()=>{const r=await api("challenges/"+$("challenge").value,{method:"POST"});report($("arenaResult"),r.actual_route+" / "+(r.passed?"Challenge passed":"Challenge failed"),r)});
$("refresh").onclick=()=>action($("refresh"),$("memoryList"),async()=>{const r=await api("memories");$("memoryList").replaceChildren();$("history").hidden=true;for(const m of r.memories){const b=el("button",m.memory_id+" / "+m.state+" / "+m.trust_score,"memory");b.onclick=async()=>{try{const t=await api("memories/"+encodeURIComponent(m.memory_id));timeline=t.timeline;$("position").max=timeline.length-1;$("position").value=timeline.length-1;$("history").hidden=false;showSnapshot()}catch(e){$("memoryList").append(el("p",e.message))}};$("memoryList").append(b)}if(!r.memories.length)$("memoryList").textContent="No tracked memories in configured datapack."});
function showSnapshot(){$("snapshot").textContent=JSON.stringify(timeline[Number($("position").value)],null,2)}
$("position").oninput=showSnapshot;
init().catch(e=>$("status").textContent=e.message);
