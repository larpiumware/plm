// Builds plm.app next to this file, in dist/. Run: npm install && npm run build
const fs=require("fs"),path=require("path"),{execFileSync}=require("child_process");
(async()=>{
  const{packager}=await import("@electron/packager");
  fs.writeFileSync(path.join(__dirname,"where.json"),JSON.stringify({folder:path.dirname(__dirname)}));   // the app runs plm from this folder
  const[out]=await packager({dir:__dirname,name:"plm",platform:"darwin",arch:"arm64",out:path.join(__dirname,"dist"),overwrite:true,icon:path.join(__dirname,"icon.icns"),
    appBundleId:"labs.riggplop.plm",ignore:[/^\/dist/,/^\/build\.js/,/icon\.(icns|svg)/],
    extendInfo:{NSMicrophoneUsageDescription:"plm listens only while you use voice typing, and turns it into words on this Mac."}});
  execFileSync("codesign",["--force","--deep","--sign","-",path.join(out,"plm.app")]);   // signed for this Mac only
  console.log("Built "+path.join(out,"plm.app"));
})().catch(e=>{console.error(e);process.exit(1)});
