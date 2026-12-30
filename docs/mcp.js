// Connects plm to MCP servers (the "Streamable HTTP" kind), and reads the tool calls plm writes. Used by the website and the Mac version.
// send(url, headers, body, signal) -> {status, session, type, text}. The website asks the server itself; on a Mac, chat.py passes it on.
const VERSION="2025-06-18";
export function goodUrl(u){   // https, or something running on this computer
  let x;try{x=new URL(u)}catch{return false}
  return x.protocol==="https:"||(x.protocol==="http:"&&["localhost","127.0.0.1","[::1]"].includes(x.hostname));
}
export async function direct(url,headers,body,signal){
  let r;
  try{r=await fetch(url,{method:"POST",headers,body,signal,credentials:"omit"})}
  catch(e){if(signal?.aborted)throw e;throw new Error("Couldn't reach it. It may be off, or it may not allow websites to connect. The Mac version of plm can still use those.")}
  const type=r.headers.get("content-type")||"",out={status:r.status,session:r.headers.get("mcp-session-id"),type,text:""};
  if(!type.includes("event-stream")){out.text=await r.text();return out}
  const id=JSON.parse(body).id,reader=r.body.getReader(),dec=new TextDecoder();   // a stream may stay open, so stop at our answer
  for(;;){const{value,done}=await reader.read();if(value)out.text+=dec.decode(value,{stream:true});if(done||find(out.text,id)){reader.cancel().catch(()=>{});return out}}
}
export async function viaMac(url,headers,body,signal){
  const r=await fetch("/mcp",{method:"POST",signal,headers:{"Content-Type":"application/json"},body:JSON.stringify({url,headers,body})});
  if(!r.ok)throw new Error("plm couldn't pass that on. Is python3 chat.py running?");
  const d=await r.json();if(d.error)throw new Error(d.error);return d;
}
function find(text,id){   // our answer inside an event stream
  for(const ev of text.split(/\r?\n\r?\n/)){
    const data=ev.split(/\r?\n/).filter(l=>l.startsWith("data:")).map(l=>l.slice(5).trimStart()).join("\n");
    try{const m=JSON.parse(data);if(m.id===id&&("result"in m||"error"in m))return m}catch{}
  }
}
export async function connect(server,send,signal){
  if(!goodUrl(server.url))throw new Error("The address must start with https://, or be on this computer.");
  let id=0,session=null,version=null;
  const rpc=async(method,params,note,stop=signal)=>{
    const headers={"Content-Type":"application/json","Accept":"application/json, text/event-stream"};
    if(server.token)headers.Authorization="Bearer "+server.token;
    if(session)headers["Mcp-Session-Id"]=session;
    if(version)headers["MCP-Protocol-Version"]=version;
    const n=note?undefined:++id,r=await send(server.url,headers,JSON.stringify({jsonrpc:"2.0",id:n,method,params}),stop);
    if(r.session)session=r.session;
    if(r.status===401||r.status===403)throw new Error("It needs a key, or the key isn't right.");
    if(r.status===404&&session)throw Object.assign(new Error("The connection ran out."),{stale:true});
    if(r.status>=400)throw new Error(`It answered with an error (${r.status}).`);
    if(note)return;
    let m;try{m=r.type.includes("event-stream")?find(r.text,n):JSON.parse(r.text)}catch{}
    if(!m)throw new Error("It didn't answer like an MCP server. Check the address.");
    if(m.error)throw new Error(m.error.message||"It answered with an error.");
    return m.result;
  };
  version=(await rpc("initialize",{protocolVersion:VERSION,capabilities:{},clientInfo:{name:"plm",version:"3.2"}})).protocolVersion;
  await rpc("notifications/initialized",{},true);
  const tools=[];let cursor;
  do{const r=await rpc("tools/list",cursor?{cursor}:{});tools.push(...r.tools||[]);cursor=r.nextCursor}while(cursor&&tools.length<200);
  return{tools,async call(name,args,stop){   // its own stop: the connection outlives the message it was made for
    const r=await rpc("tools/call",{name,arguments:args},false,stop??null);
    const text=(r.content||[]).map(c=>c.type==="text"?c.text:c.type==="resource"?c.resource?.text||"":`[${c.type}]`).join("\n")||(r.structuredContent?JSON.stringify(r.structuredContent):"done");
    return{ok:!r.isError,text};
  }};
}

// ---------- what plm sees ----------
const words=t=>new Set((t.toLowerCase().match(/[a-z]{3,}/g)||[]));
export function forPlm(list,message,max=8){   // [{tool,server}] -> a short, simple list: plm is small, so it only gets the tools that fit best
  const want=words(message),used=new Set();
  return list.map((x,i)=>({...x,i,fit:[...words(x.tool.name.replace(/[_-]/g," ")+" "+(x.tool.description||""))].filter(w=>want.has(w)).length}))
    .sort((a,b)=>b.fit-a.fit||a.i-b.i).slice(0,max).map(x=>{
      let name=x.tool.name.replace(/\W/g,"_");while(used.has(name))name+="_2";used.add(name);
      const s=x.tool.inputSchema||{},props={};
      for(const[k,p]of Object.entries(s.properties||{})){
        props[k]={type:[].concat(p.type||"string").find(t=>t!=="null")};
        if(p.description)props[k].description=String(p.description).slice(0,120);
        if(p.enum)props[k].enum=p.enum.slice(0,12);
      }
      return{...x,name,spec:{name,description:String(x.tool.description||"").slice(0,240),parameters:{type:"object",properties:props,required:s.required||[]}}};
    });
}
export const CALL=/<\|tool_call_start\|>([\s\S]*?)(?:<\|tool_call_end\|>|$)/;
export function readCalls(src){   // [name(a="x", b=2), ...] as plm writes it. Only read, never run. null if it isn't right
  let i=0;
  const ws=()=>{while(/\s/.test(src[i]||""))i++},bad=()=>{throw 0},eat=c=>{ws();if(src[i]!==c)bad();i++},at=c=>{ws();return src[i]===c};
  const word=()=>{ws();const m=/^[A-Za-z_]\w*/.exec(src.slice(i));if(!m)bad();i+=m[0].length;return m[0]};
  const list=(end,item)=>{const out=[];while(!at(end)){out.push(item());if(!at(end))eat(",")}i++;return out};
  const value=()=>{
    ws();const c=src[i];
    if(c==='"'||c==="'"){
      let s="";i++;
      while(src[i]!==c){if(i>=src.length)bad();if(src[i]==="\\"){i++;s+={n:"\n",t:"\t",r:"\r"}[src[i]]??src[i]}else s+=src[i];i++}
      i++;return s;
    }
    if(c==="["){i++;return list("]",value)}
    if(c==="{"){i++;return Object.fromEntries(list("}",()=>{const k=value();eat(":");return[String(k),value()]}))}
    const n=/^-?\d+(\.\d+)?([eE][-+]?\d+)?/.exec(src.slice(i));if(n){i+=n[0].length;return Number(n[0])}
    const w=word();return w in WORDS?WORDS[w]:bad();
  };
  try{
    eat("[");
    const calls=list("]",()=>{const name=word();eat("(");return{name,args:Object.fromEntries(list(")",()=>{const k=word();eat("=");return[k,value()]}))}});
    return calls.length?calls:null;
  }catch(e){if(e===0)return null;throw e}
}
const WORDS=Object.assign(Object.create(null),{True:true,False:false,None:null,true:true,false:false,null:null});
export function tidyArgs(args,schema={}){   // "5" where a number is wanted, and the other way round
  return Object.fromEntries(Object.entries(args).map(([k,v])=>{
    const t=[].concat(schema.properties?.[k]?.type||[]);
    if(t.includes("string")&&typeof v==="number")v=String(v);
    else if((t.includes("number")||t.includes("integer"))&&typeof v==="string"&&v.trim()&&!isNaN(v))v=Number(v);
    else if(t.includes("boolean")&&/^(true|false)$/i.test(v))v=/^true$/i.test(v);
    return[k,v];
  }));
}
