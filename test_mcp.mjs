// Checks docs/mcp.js. Run: node test_mcp.mjs
import assert from "node:assert/strict";
import{connect,forPlm,goodUrl,readCalls,tidyArgs,CALL}from"./docs/mcp.js";
assert.deepEqual(readCalls(`[a(x="it's, (ok)", n=-2.5, t=True, l=[1, 'b'], d={"k": None}), b_2()]`),[{name:"a",args:{x:"it's, (ok)",n:-2.5,t:true,l:[1,"b"],d:{k:null}}},{name:"b_2",args:{}}]);
for(const bad of["","[]","[f(x=)]","[f(x=\"a)]","alert(1)","[f(x=constructor)]","[f(1)]"])assert.equal(readCalls(bad),null,bad);
assert.equal(CALL.exec('<|tool_call_start|>[f()]<|tool_call_end|>')[1],"[f()]");
assert.deepEqual(tidyArgs({a:5,b:"7",c:"True"},{properties:{a:{type:"string"},b:{type:"integer"},c:{type:"boolean"}}}),{a:"5",b:7,c:true});
assert(goodUrl("https://x.com/mcp")&&goodUrl("http://localhost:3000")&&!goodUrl("http://x.com")&&!goodUrl("file:///etc")&&!goodUrl("hi"));
const t=(name,description)=>({tool:{name,description,inputSchema:{}},server:{}});
assert.deepEqual(forPlm([t("a-b","x"),t("a.b","y"),t("weather","city weather")],"weather please",2).map(x=>x.name),["weather","a_b"]);
// a pretend server: answers once as json and once as a stream, needs the session it gave out
const seen=[],send=async(url,h,body)=>{
  const m=JSON.parse(body);seen.push(m.method);
  if(m.method!=="initialize")assert.equal(h["Mcp-Session-Id"],"s1");
  const ok=result=>({status:200,session:"s1",type:"application/json",text:JSON.stringify({jsonrpc:"2.0",id:m.id,result})});
  if(m.method==="initialize")return ok({protocolVersion:"2025-06-18"});
  if(m.method==="tools/list")return m.params.cursor?ok({tools:[{name:"two"}]}):ok({tools:[{name:"one"}],nextCursor:"n"});
  if(m.method==="tools/call")return{status:200,type:"text/event-stream",text:`event: message\r\ndata: {"method":"notifications/progress"}\r\n\r\ndata: {"id":${m.id},"result":{"content":[{"type":"text","text":"hi"}],"isError":true}}\r\n\r\n`};
  return{status:202,type:"",text:""};
};
const c=await connect({url:"https://x.com",token:"k"},send);
assert.deepEqual(c.tools.map(x=>x.name),["one","two"]);assert.deepEqual(await c.call("one",{}),{ok:false,text:"hi"});
assert.equal(seen[1],"notifications/initialized");
await assert.rejects(connect({url:"https://x.com"},async()=>({status:401,type:"",text:""})),/key/);
console.log("mcp.js ok");
