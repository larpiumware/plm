// The plm desktop app: starts plm's server (chat.py) in the background and shows it in its own window.
const{app,BrowserWindow,Menu,dialog,session,shell,systemPreferences}=require("electron");
const{spawn}=require("child_process"),fs=require("fs"),path=require("path");
const HOME=require("./where.json").folder,URL_="http://127.0.0.1:8377/";   // where.json is written by build.js. the port never changes, because your chats are saved under it
let server=null,win=null,quitting=false,log="";

function fail(why){dialog.showErrorBox("plm couldn't start",why);quitting=true;app.quit()}
async function up(){try{return(await fetch(URL_)).ok}catch{return false}}
async function start(){
  const python=path.join(HOME,"env/bin/python");
  if(!fs.existsSync(python)||!fs.existsSync(path.join(HOME,"chat.py")))return fail(`The plm folder isn't where it was:\n${HOME}\n\nMove it back, or build the app again.`);
  if(await up())return fail("Something is already using plm's place (port 8377). Quit it, or restart your Mac, and try again.");
  server=spawn(python,["chat.py","--app"],{cwd:HOME,stdio:["ignore","pipe","pipe"]});
  for(const s of[server.stdout,server.stderr])s.on("data",d=>log=(log+d).slice(-1500));
  server.on("exit",()=>{if(!quitting)fail("plm's server stopped.\n\n"+log)});
  for(let i=0;i<240&&!quitting;i++){if(await up())return open();await new Promise(r=>setTimeout(r,250))}
  if(!quitting)fail("plm took too long to wake up.\n\n"+log);
}
function open(){
  win=new BrowserWindow({width:1180,height:820,minWidth:420,minHeight:520,backgroundColor:"#1f1f1e",title:"plm",titleBarStyle:"hiddenInset",trafficLightPosition:{x:16,y:14},webPreferences:{sandbox:true,contextIsolation:true,nodeIntegration:false}});
  win.webContents.setUserAgent(win.webContents.getUserAgent()+" plm-desktop");
  const outside=u=>{if(/^https?:/.test(u))shell.openExternal(u)};
  win.webContents.setWindowOpenHandler(({url})=>{outside(url);return{action:"deny"}});
  win.webContents.on("will-navigate",(e,url)=>{if(!url.startsWith(URL_)){e.preventDefault();outside(url)}});
  win.on("closed",()=>win=null);
  win.loadURL(URL_);
}
if(!app.requestSingleInstanceLock())app.quit();
else{
  app.on("second-instance",()=>{if(win){if(win.isMinimized())win.restore();win.focus()}});
  app.whenReady().then(()=>{
    const ours=o=>o.startsWith("http://127.0.0.1:8377");
    session.defaultSession.setPermissionRequestHandler(async(wc,what,done,d)=>{   // plm may only use the microphone and copy text
      if(!ours(d.requestingUrl||wc.getURL()))return done(false);
      if(what==="media")return done(!(d.mediaTypes||[]).includes("video")&&await systemPreferences.askForMediaAccess("microphone"));
      done(what==="clipboard-sanitized-write");
    });
    Menu.setApplicationMenu(Menu.buildFromTemplate([{role:"appMenu"},{role:"fileMenu"},{role:"editMenu"},{role:"viewMenu"},{role:"windowMenu"}]));
    start();
  });
  app.on("activate",()=>{if(!win&&server)open()});
  app.on("window-all-closed",()=>app.quit());
  app.on("before-quit",()=>quitting=true);
  app.on("will-quit",()=>server?.kill());
}
