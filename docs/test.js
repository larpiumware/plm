const PYODIDE="https://cdn.jsdelivr.net/pyodide/v0.29.5/full/";
const CSP=net=>`default-src 'none'; script-src 'unsafe-inline' 'unsafe-eval' blob:${net}; worker-src blob:; connect-src${net||" 'none'"}`;
const JS=`onmessage=e=>{
  const out=[],show=v=>typeof v==="string"?v:v===undefined?"undefined":JSON.stringify(v)??String(v);
  for(const k of["log","info","warn","error"])console[k]=(...a)=>{if(out.length<200)out.push(a.map(show).join(" "))};
  let done=false;const send=(ok,extra)=>{if(done)return;done=true;postMessage({ok,output:[...out,...extra?[extra]:[]].join("\\n").slice(0,4000)})};
  onunhandledrejection=x=>send(false,String(x.reason));onerror=(m)=>{send(false,m);return true};
  try{(0,eval)(e.data);setTimeout(()=>send(true),50)}catch(x){send(false,String(x))}
};`;
const PY=`let ready;
onmessage=async e=>{
  let out="";const add=t=>{if(out.length<4000)out+=t+"\\n"};
  try{
    ready??=(async()=>{importScripts("${PYODIDE}pyodide.js");return loadPyodide({indexURL:"${PYODIDE}"})})();
    const py=await ready;postMessage({ready:true});
    py.setStdout({batched:add});py.setStderr({batched:add});py.setStdin({error:true});
    const ns=py.runPython("{'__name__':'__main__'}");
    try{await py.runPythonAsync(e.data,{globals:ns});postMessage({ok:true,output:out.trim()})}
    catch(x){postMessage({ok:false,output:(out+String(x.message||x).replace(/^Traceback[^]*?(?=  File "<exec>")/,"")).trim().slice(-4000)})}
    finally{ns.destroy()}
  }catch(x){ready=null;postMessage({ok:null,output:"Couldn't load Python. Check your connection."})}
};`;
const rooms={};
function room(kind){
  if(rooms[kind])return rooms[kind];
  const frame=document.createElement("iframe");frame.hidden=true;frame.setAttribute("sandbox","allow-scripts");
  const body=JSON.stringify(kind==="python"?PY:JS).replace(/</g,"\\u003c");
  frame.srcdoc=`<!doctype html><meta http-equiv="Content-Security-Policy" content="${CSP(kind==="python"?" https://cdn.jsdelivr.net":"")}"><script>
    const w=new Worker(URL.createObjectURL(new Blob([${body}],{type:"text/javascript"})));
    w.onmessage=e=>parent.postMessage(e.data,"*");w.onerror=e=>parent.postMessage({ok:false,output:e.message||"It stopped working."},"*");
    onmessage=e=>{if(e.source===parent)w.postMessage(e.data)};
  <\/script>`;
  const loaded=new Promise(r=>frame.onload=r);document.body.append(frame);
  return rooms[kind]={frame,loaded,last:Promise.resolve()};
}
function close(kind){rooms[kind]?.frame.remove();delete rooms[kind]}
async function once(kind,code,signal){
  const{frame,loaded}=room(kind);await loaded;
  return new Promise((done,stop)=>{
    let timer;
    const end=(r,shut)=>{clearTimeout(timer);removeEventListener("message",hear);signal?.removeEventListener("abort",quit);if(shut)close(kind);r instanceof Error?stop(r):done(r)};
    const wait=(ms,r)=>{clearTimeout(timer);timer=setTimeout(()=>end(r,true),ms)};
    const slow={ok:false,output:"Stopped after 5 seconds. It may be stuck in a loop."},quit=()=>end(new Error("stopped"),true);
    const hear=e=>{if(e.source!==frame.contentWindow)return;if(e.data.ready)return wait(5000,slow);end({ok:e.data.ok,output:String(e.data.output||"")},kind==="js")};
    addEventListener("message",hear);signal?.addEventListener("abort",quit);
    kind==="python"?wait(90000,{ok:null,output:"Python took too long to load."}):wait(5000,slow);
    frame.contentWindow.postMessage(code,"*");
  });
}
export function run(kind,code,signal){
  const r=room(kind),mine=r.last.then(()=>once(kind,code,signal));
  r.last=mine.catch(()=>{});return mine;
}

const KINDS={python:"python",py:"python",javascript:"js",js:"js",html:"html"};
export function pieces(text){
  const found={};
  for(const[,lang,code]of text.matchAll(/```(\w*)\n([\s\S]*?)```/g)){const k=KINDS[lang.toLowerCase()];if(k)(found[k]??=[]).push(code)}
  const kind=["python","js","html"].find(k=>found[k]);
  return kind?{kind,code:found[kind].join("\n")}:null;
}
export const cantRun=(kind,code)=>kind==="js"&&/\b(document|window|require|alert|prompt|localStorage|process)\b|^\s*(import|export)\b/m.test(code)||kind==="python"&&/\binput\s*\(|\b(tkinter|pygame|turtle)\b/.test(code);
export function reads(code){
  for(const[,attrs,body]of code.matchAll(/<script\b([^>]*)>([\s\S]*?)<\/script>/gi)){
    if(/\bsrc\s*=|type\s*=\s*["']?(module|application|text\/(?!javascript))/i.test(attrs))continue;
    try{new Function(body)}catch(e){return String(e)}
  }
  return"";
}
export function callable(kind,code){
  const names=[...code.matchAll(kind==="python"?/^def ([A-Za-z]\w*)\(/gm:/^(?:async )?function ([A-Za-z_$][\w$]*)\(|^(?:const|let|var) ([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?(?:\([^)]*\)|\w+)\s*=>/gm)].map(m=>m[1]||m[2]);
  return names.at(-1)||"";
}
export function example(kind,name,text){
  const start=kind==="python"?"print(":"console.log(";
  for(let l of text.replace(/```\w*/g,"").split("\n")){
    l=l.trim().replace(/;$/,"");
    if(l.length>300||l.includes("...")||!l.endsWith(")"))continue;
    if(l.startsWith(name+"("))return start+l+")";
    if(l.startsWith(start)&&l.includes(name+"("))return l;
  }
  return"";
}
