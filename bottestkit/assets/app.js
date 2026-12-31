"use strict";
const $=id=>document.getElementById(id);
let report=null;
let loadSequence=0;
function download(name,data){
  const blob=new Blob([JSON.stringify(data,null,2)],{type:"application/json"});
  const url=URL.createObjectURL(blob);
  const a=document.createElement("a");a.href=url;a.download=name;a.click();URL.revokeObjectURL(url);
}
async function load(){
  const sequence=++loadSequence;
  try{
    const response=await fetch("/api/scenario/"+encodeURIComponent($("preset").value));
    if(!response.ok)throw Error("Could not load template");
    const data=await response.json();
    if(sequence!==loadSequence)return;
    $("scenario").value=JSON.stringify(data,null,2);
    $("status").textContent="Example loaded";
  }catch(error){$("status").textContent=error.message}
}
function display(result){
  report=result;$("passed").textContent=result.passed;$("failed").textContent=result.failed;
  $("results").replaceChildren();
  for(const step of result.steps){
    const row=document.createElement("div");row.className="row";
    const tag=document.createElement("span");tag.className=step.passed?"ok":"bad";tag.textContent=step.passed?"PASS":"FAIL";
    const detail=document.createElement("div");detail.className="detail";detail.textContent=step.name;
    const sub=document.createElement("small");sub.textContent=step.failures.join(" · ")||("HTTP "+step.status);detail.append(sub);
    const time=document.createElement("span");time.className="ms";time.textContent=step.duration_ms+" ms";
    row.append(tag,detail,time);$("results").append(row);
  }
  $("report").disabled=false;
}
$("preset").addEventListener("change",load);
$("reset").addEventListener("click",load);
$("mode").addEventListener("change",()=>{$("urlbox").hidden=$("mode").value!=="local"});
$("download").addEventListener("click",()=>{try{download("scenario.json",JSON.parse($("scenario").value))}catch(e){$("status").textContent=e.message}});
$("report").addEventListener("click",()=>{if(report)download("test-report.json",report)});
$("run").addEventListener("click",async()=>{
  $("run").disabled=true;
  $("status").textContent="Running…";
  report=null;$("report").disabled=true;$("results").replaceChildren();$("passed").textContent="—";$("failed").textContent="—";
  try{
    const scenario=JSON.parse($("scenario").value);
    const response=await fetch("/api/run",{method:"POST",headers:{"Content-Type":"application/json","X-BotTestKit-Lab":"1"},body:JSON.stringify({scenario,mode:$("mode").value,url:$("url").value})});
    const result=await response.json();if(!response.ok)throw Error(result.error||"Run failed");
    display(result);$("status").textContent=result.failed?"Some checks failed":"All checks passed";
  }catch(error){$("status").textContent=error.message}
  finally{$("run").disabled=false}
});
load();
