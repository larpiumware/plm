// Reads what you attach, inside your browser: a small vision model looks at pictures, and text is taken out of PDFs and files.
// plm itself only reads text, so it gets what this finds as notes.
import{AutoModelForImageTextToText,AutoProcessor,RawImage,env,pipeline}from"https://cdn.jsdelivr.net/npm/@huggingface/transformers@4.4.0";
const EYES="onnx-community/LFM2.5-VL-450M-ONNX",VERSION="24e63007ff1aaafbde27c89eb01a0513f4f61482";
const PDF="https://cdn.jsdelivr.net/npm/pdfjs-dist@6.5.438/build/";
const say=m=>Object.assign(new Error(m),{plain:true});   // plain: written for the person, so the page shows it as it is

async function online(load){   // these models come from the internet once; brain.js uses the same settings for its own files, so they're put back after
  const{allowRemoteModels,allowLocalModels,useBrowserCache}=env;
  Object.assign(env,{allowRemoteModels:true,allowLocalModels:false,useBrowserCache:true});
  try{return await load()}finally{Object.assign(env,{allowRemoteModels,allowLocalModels,useBrowserCache})}
}

let eyes=null,ears=null;
async function open(status){
  if(!navigator.gpu||!await navigator.gpu.requestAdapter())throw say("I need WebGPU to look at pictures, and this browser doesn't have it. Try a recent Chrome, Edge or Safari.");
  const sizes={};
  const progress_callback=p=>{
    if(p.status!=="progress"||!p.total)return;
    sizes[p.file]=p.loaded;
    status(`Getting my eyes ready: ${(Object.values(sizes).reduce((a,n)=>a+n,0)/1e6).toFixed(0)} of about 370 MB (only downloads once)`);
  };
  return online(async()=>{try{
    const o={revision:VERSION,progress_callback};
    const processor=await AutoProcessor.from_pretrained(EYES,o);
    const model=await AutoModelForImageTextToText.from_pretrained(EYES,{...o,device:"webgpu",dtype:{vision_encoder:"q4",embed_tokens:"q4",decoder_model_merged:"q4"}});
    return{processor,model};
  }catch(e){console.error(e);throw say("I couldn't load my eyes. Check your internet connection and try again.")}});
}

export async function look(picture,question,status){
  status("Getting my eyes ready");
  eyes??=open(status).catch(e=>{eyes=null;throw e});   // a failed download can be tried again
  const{processor,model}=await eyes;
  status("Looking at your picture");
  const see=async text=>{
    const prompt=processor.apply_chat_template([{role:"user",content:[{type:"image"},{type:"text",text}]}],{add_generation_prompt:true});
    const inputs=await processor(await RawImage.fromURL(picture),prompt,{add_special_tokens:false});
    const out=await model.generate({...inputs,max_new_tokens:200,do_sample:false,repetition_penalty:1.05});
    return processor.batch_decode(out.slice(null,[inputs.input_ids.dims.at(-1),null]),{skip_special_tokens:true})[0].trim();
  };
  const about=await see("Describe this image in detail, including any text you can read in it.");
  return question?`${about}\nAbout the question "${question}": ${await see(question)}`:about;
}

export async function readPdf(data){
  const pdf=await import(PDF+"pdf.min.mjs");
  pdf.GlobalWorkerOptions.workerSrc=PDF+"pdf.worker.min.mjs";
  let doc;
  try{doc=await pdf.getDocument({data}).promise}catch{throw say("I couldn't open that PDF. It may be locked or damaged.")}
  let text="";
  for(let i=1;i<=doc.numPages&&text.length<20000;i++)text+=(await(await doc.getPage(i)).getTextContent()).items.map(t=>t.str+(t.hasEOL?"\n":"")).join("")+"\n";
  if(!text.trim())throw say("That PDF has no text in it, only pictures. Try attaching a screenshot of the page instead.");
  return text.trim();
}

// for the mac app: turns a recording into words on this computer
export async function hear(blob,status){
  status("Getting my ears ready");
  ears??=online(()=>pipeline("automatic-speech-recognition","onnx-community/whisper-base",{revision:"27a07b4b52b3a4c5886134bb4320e93e1a4bbc7c",dtype:"q8",device:"wasm"}))
    .catch(e=>{ears=null;console.error(e);throw say("I couldn't load my ears. Check your internet connection and try again.")});
  const listen=await ears;
  status("Writing down what you said");
  const sound=new AudioContext({sampleRate:16000});
  try{
    const audio=(await sound.decodeAudioData(await blob.arrayBuffer())).getChannelData(0);
    if(audio.reduce((m,x)=>Math.max(m,Math.abs(x)),0)<.01)return"";   // silence: the model makes words up if it gets nothing
    const{text}=await listen(audio,{chunk_length_s:30,language:navigator.language.split("-")[0],task:"transcribe"});
    return text.trim();
  }finally{sound.close()}
}
