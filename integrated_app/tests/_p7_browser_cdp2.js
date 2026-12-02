const fs=require('fs');
const path=require('path');
const {spawn}=require('child_process');
const ROOT=process.cwd();
const outdir=path.join(ROOT,'integrated_app/tests/browser_artifacts');
const edge='C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe';
const py=path.join(ROOT,'.venv/Scripts/python.exe');
function sleep(ms){return new Promise(r=>setTimeout(r,ms));}
async function waitHealth(url,timeout=120000){const t0=Date.now(); while(Date.now()-t0<timeout){try{const r=await fetch(url,{signal:AbortSignal.timeout(10000)}); if(r.ok) return true;}catch{} await sleep(1000);} return false;}
async function run(){
  const server=spawn(py,['integrated_app/app.py'],{cwd:ROOT,stdio:['ignore','pipe','pipe']});
  server.stdout.pipe(fs.createWriteStream(path.join(outdir,'browser_server2_out.log')));
  server.stderr.pipe(fs.createWriteStream(path.join(outdir,'browser_server2_err.log')));
  if(!await waitHealth('http://127.0.0.1:5000/api/health')){console.log('NO_SERVER'); server.kill(); process.exit(1);} 
  const port=9225, profile=path.join(outdir,'edge-cdp-profile2');
  const browser=spawn(edge,[`--remote-debugging-port=${port}`,'--headless=new','--disable-gpu','--no-first-run',`--user-data-dir=${profile}`,'about:blank'],{stdio:'ignore'});
  await sleep(3000);
  const ver=await (await fetch(`http://127.0.0.1:${port}/json/version`)).json();
  const ws=new WebSocket(ver.webSocketDebuggerUrl);
  const pending=new Map(); let nextId=1; const consoleMsgs=[]; const pageErrors=[];
  ws.onmessage=(e)=>{const msg=JSON.parse(e.data); if(msg.id){const p=pending.get(msg.id); if(p){pending.delete(msg.id); msg.error?p.reject(msg.error):p.resolve(msg.result);}} else { if(msg.method==='Runtime.consoleAPICalled') consoleMsgs.push(msg.params); if(msg.method==='Runtime.exceptionThrown') pageErrors.push(msg.params); }};
  await new Promise(r=>ws.onopen=r);
  function send(method,params={}){const id=nextId++; const pr=new Promise((res,rej)=>pending.set(id,{resolve:res,reject:rej})); ws.send(JSON.stringify({id,method,params})); return pr;}
  await send('Runtime.enable'); await send('Page.enable'); await send('Log.enable');
  await send('Page.navigate',{url:'http://127.0.0.1:5000/'}); await sleep(5000);
  const evalRes=async(expr)=>{const r=await send('Runtime.evaluate',{expression:expr,returnByValue:true,awaitPromise:true}); return r.result?.value;};
  const checks={};
  checks.title=await evalRes('document.title');
  for(const id of ['participantIdInput','ageInput','eyeSelect','btnPredict','btnDownload','btnStart','summaryModal','predictionModal','calibrationModal']) checks['has_'+id]=await evalRes(`!!document.getElementById(${JSON.stringify(id)})`);
  checks.hasNearFar=await evalRes('document.body.innerText.includes("40 cm") && document.body.innerText.includes("80 cm")');
  checks.hasBlur=await evalRes('document.body.innerText.toLowerCase().includes("blurry")');
  const sim=await evalRes(`(async function(){
    try{
      selectOrder(true);
      document.getElementById('setSelect').value='0'; startTest();
      function fillDist(dist){ const sizes=getSizes(dist); allReadings[dist]=sizes.map(()=>[]); blurred[dist]={}; for(let i=0;i<sizes.length;i++){ for(let j=0;j<5;j++){ allReadings[dist][i].push({letter:'E',correct:j<4,rt_ms:700+j*10+i*5}); } blurred[dist][sizes[i]]=(i%2); } }
      fillDist('near'); fillDist('far'); currentDist='far'; firstDistDone=true; testRunning=true; sizeIndex=4; letterIndex=5;
      document.getElementById('participantIdInput').value='P_BROWSER'; document.getElementById('ageInput').value='25'; document.getElementById('eyeSelect').value='right';
      captureCurrentEyeSession();
      document.getElementById('eyeSelect').value='left';
      eyeSessions.left=JSON.parse(JSON.stringify(eyeSessions.right)); eyeSessions.left.eye='left'; updateEyeStatus();
      const payload=buildPredictionPayload();
      const resp=await fetch('/api/predict',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});
      const data=await resp.json(); renderPrediction(data);
      let csvOk=false; const orig=URL.createObjectURL; URL.createObjectURL=(b)=>{csvOk=true; return 'blob:test';}; const ac=HTMLAnchorElement.prototype.click; let clicked=false; HTMLAnchorElement.prototype.click=function(){clicked=true;};
      try{ downloadCSV(); } finally { URL.createObjectURL=orig; HTMLAnchorElement.prototype.click=ac; }
      return {ok:data.ok,status:resp.status,n:data.n_eyes,eyes:data.results?.map(r=>({eye:r.eye,sphere:r.sphere_d_mean,p:r.classification.p_myopia_mean})),modal:document.getElementById('predictionModal').classList.contains('active'),csv:{csvOk,clicked},predictDisabled:document.getElementById('btnPredict').disabled};
    }catch(e){ return {error:String(e), stack:(e.stack||'').split('\n').slice(0,4).join('\n')}; }
  })()`);
  checks.sim=sim;
  checks.consoleErrors=consoleMsgs.filter(m=>m.type==='error').map(m=>m.args?.map(a=>a.value||a.description).join(' '));
  checks.pageErrors=pageErrors.map(e=>e.exceptionDetails?.text+' '+(e.exceptionDetails?.exception?.description||''));
  fs.writeFileSync(path.join(outdir,'browser_checks.json'),JSON.stringify(checks,null,2));
  console.log(JSON.stringify({ok:sim?.ok,consoleErr:checks.consoleErrors.length,pageErr:checks.pageErrors.length,err:sim?.error}));
  ws.close(); browser.kill(); server.kill();
}
run().catch(e=>{ console.error(e.stack||e); process.exit(1); });
