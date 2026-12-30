// Runs Moth 3.2 inside the browser with WebGPU. Nothing you type leaves the page.
import{AutoModelForCausalLM,AutoTokenizer,InterruptableStoppingCriteria,TextStreamer,env}from"https://cdn.jsdelivr.net/npm/@huggingface/transformers@4.4.0";
env.allowRemoteModels=false;env.allowLocalModels=true;
env.useBrowserCache=false;   // the browser's own cache still keeps the files, but notices when a new moth is published
env.localModelPath=new URL("./model/",import.meta.url).pathname;   // a path, because the library treats full addresses as remote

let brain=null;
async function load(status){
  if(!navigator.gpu||!await navigator.gpu.requestAdapter())
    throw new Error("i need WebGPU to think, and this browser doesn't have it. try a recent Chrome, Edge or Safari.");
  const sizes={};
  const progress_callback=p=>{
    if(p.status!=="progress"||!p.total)return;
    sizes[p.file]=[p.loaded,p.total];
    const mb=Object.values(sizes).reduce((a,[n])=>a+n,0)/1e6;
    status(`Loading my brain: ${mb.toFixed(0)} of about 300 MB (only downloads once)`);
  };
  status("Loading my brain");
  const tokenizer=await AutoTokenizer.from_pretrained("moth3",{progress_callback});
  const model=await AutoModelForCausalLM.from_pretrained("moth3",{dtype:"q4",device:"webgpu",progress_callback});
  return{tokenizer,model};
}

// calls on() with the same events as chat.py, so the page works the same either way
export async function think(history,text,on,signal,{tools=[],after=[],system=""}={}){
  const status=t=>on({type:"status",text:t});
  brain??=load(status).catch(e=>{brain=null;throw e});   // a failed download can be tried again
  const{tokenizer,model}=await brain;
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
  const tps=()=>count>1?(count-1)/((last-first)/1000):0;   // writing speed: reading the question isn't counted
  const streamer=new TextStreamer(tokenizer,{skip_prompt:true,skip_special_tokens:false,   // the marks around a tool call are special too
   
    token_callback_function:()=>{last=performance.now();first||=last;count++},
    callback_function:t=>{reply=(reply+t).replace(/<\|(?:im_end|endoftext|startoftext|im_start)\|>/g,"");on({type:"ideas",ideas:[reply.trim()],tps:tps()})}});
  await model.generate({...inputs,max_new_tokens:512,do_sample:true,temperature:0.1,top_k:50,repetition_penalty:1.05,streamer,stopping_criteria:stop});
  if(!signal.aborted)on({type:"done",reply:reply.trim()||"hmm, i'm not sure.",ideas:[],tps:tps()});
}

// a short name for the chat, or "" to keep the first words you typed. Same rules as moth3.py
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
