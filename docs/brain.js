import{AutoModelForCausalLM,AutoTokenizer,InterruptableStoppingCriteria,TextStreamer,env}from"https://cdn.jsdelivr.net/npm/@huggingface/transformers@4.4.0";
const MODELS={
  "3.3":{id:"plm33",size:670,at:"model/{model}/"},
  "3.2":{id:"moth3",size:300,at:"cf32428eeb1693cb99e45f64ed69deb6021dd31d/docs/model/{model}/"},
  "3.1":{id:"plm31",size:300,at:"f11f7e81b5cf8cd81f97288fcfbdcdb3790e5b2e/{model}/"}
};
const HERE=new URL("./",import.meta.url).href,GITHUB="https://raw.githubusercontent.com/larpiumware/plm/";
env.allowLocalModels=false;env.allowRemoteModels=true;
env.fetch=async(url,options)=>{
  const r=await fetch(url,options);
  if(new Headers(options?.headers).get("range")!=="bytes=0-0")return r;
  r.body?.cancel().catch(()=>{});
  return new Response(null,{status:r.status,headers:r.headers});
};

let brain=null,awake="";
async function wake(version,status){
  if(awake!==version){
    const old=brain;brain=null;awake=version;
    if(old)await old.then(b=>b.model.dispose()).catch(()=>{});
  }
  brain??=load(version,status).catch(e=>{if(awake===version)brain=null;throw e});
  return brain;
}
async function load(version,status){
  const{id,size,at}=MODELS[version];
  env.remoteHost=id==="plm33"?HERE:GITHUB;env.remotePathTemplate=at;env.useBrowserCache=id!=="plm33";
  if(!navigator.gpu||!await navigator.gpu.requestAdapter())
    throw new Error("i need WebGPU to think, and this browser doesn't have it. try a recent Chrome, Edge or Safari.");
  const sizes={};
  const progress_callback=p=>{
    if(p.status!=="progress"||!p.total)return;
    sizes[p.file]=[p.loaded,p.total];
    const mb=Object.values(sizes).reduce((a,[n])=>a+n,0)/1e6;
    status(`Loading plm ${version}: ${mb.toFixed(0)} of about ${size} MB (only downloads once)`);
  };
  status("Loading plm "+version);
  try{
    const tokenizer=await AutoTokenizer.from_pretrained(id,{progress_callback});
    const model=await AutoModelForCausalLM.from_pretrained(id,{dtype:"q4",device:"webgpu",progress_callback});
    return{tokenizer,model};
  }catch(e){console.error(e);throw new Error(`I couldn't load plm ${version}. Check your connection and try again, or pick another model.`)}
}

export async function think(history,text,on,signal,{tools=[],after=[],system="",long=false,version="3.3"}={}){
  const status=t=>on({type:"status",text:t});
  const{tokenizer,model}=await wake(version,status);
  if(signal.aborted)return;
  status("Thinking");
  const turn=rows=>rows.map(([who,content])=>({role:who==="you"?"user":who==="tool"?"tool":"assistant",content})),messages=turn(history);
  while(messages.length&&messages[0].role!=="user")messages.shift();
  messages.push({role:"user",content:text},...turn(after));
  if(system)messages.unshift({role:"system",content:system});
  const given=tools.length?{tools}:{};
  const inputs=tokenizer.apply_chat_template(messages,{...given,add_generation_prompt:true,return_dict:true});
  on({type:"context",text:tokenizer.apply_chat_template(messages,{...given,add_generation_prompt:true,tokenize:false}),tokens:inputs.input_ids.dims.at(-1),limit:32768});
  const stop=new InterruptableStoppingCriteria();
  signal.addEventListener("abort",()=>stop.interrupt());
  let reply="",count=0,first=0,last=0;
  const tps=()=>count>1?(count-1)/((last-first)/1000):0;
  const streamer=new TextStreamer(tokenizer,{skip_prompt:true,skip_special_tokens:false,
   
    token_callback_function:()=>{last=performance.now();first||=last;count++},
    callback_function:t=>{reply=(reply+t).replace(/<\|(?:im_end|endoftext|startoftext|im_start)\|>/g,"");on({type:"ideas",ideas:[reply.trim()],tps:tps()})}});
  await model.generate({...inputs,max_new_tokens:long?1024:512,do_sample:true,temperature:0.1,top_k:50,repetition_penalty:1.05,streamer,stopping_criteria:stop});
  if(!signal.aborted)on({type:"done",reply:reply.trim()||"hmm, i'm not sure.",ideas:[],tps:tps()});
}

export async function title(question,reply){
  const{tokenizer,model}=await brain;
  const ask=`Write a title for this conversation, three to five words long.\n\nUser: ${question.slice(0,300)}\nAssistant: ${reply.slice(0,300)}\n\nTitle:`;
  const inputs=tokenizer.apply_chat_template([{role:"user",content:ask}],{add_generation_prompt:true,return_dict:true});
  const out=await model.generate({...inputs,max_new_tokens:24,do_sample:false});
  const edge=/^[\s*#"'`.:]+|[\s*#"'`.:]+$/g;
  const t=tokenizer.decode(out.slice(null,[inputs.input_ids.dims.at(-1),null]).tolist()[0],{skip_special_tokens:true}).trim().split("\n")[0]
    .replace(edge,"").replace(/^(title|name|chat name)\s*:\s*/i,"").replace(edge,"");
  return t.length<=60&&t.split(/\s+/).length<=9?t:"";
}
