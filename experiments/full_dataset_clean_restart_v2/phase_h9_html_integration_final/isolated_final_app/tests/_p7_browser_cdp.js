const fs=require('fs');
const path=require('path');
const http=require('http');
const {spawn}=require('child_process');
const ROOT=process.cwd();
const outdir=path.join(ROOT,'integrated_app/tests/browser_artifacts');
fs.mkdirSync(outdir,{recursive:true});
const edge='C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe';
const py=path.join(ROOT,'.venv/Scripts/python.exe');
function sleep(ms){return new Promise(r=>setTimeout(r,ms));}
async function waitHealth(url,timeout=120000){
  const t0=Date.now();
  while(Date.now()-t0<timeout){
    try{ const r=await fetch(url,{signal:AbortSignal.timeout(10000)}); if(r.ok) return true; }catch{}
    await sleep(1000);
  } return false;
}
function cdpSend(ws,id,method,params={}){ ws.send(JSON.stringify({id,method,params})); }
async function run(){
  const server=spawn(py,['integrated_app/app.py'],{cwd:ROOT,stdio:['ignore','pipe','pipe']});
  server.stdout.pipe(fs.createWriteStream(path.join(outdir,'browser_server_out.log')));
  server.stderr.pipe(fs.createWriteStream(path.join(outdir,'browser_server_err.log')));
  const ok=await waitHealth('http://127.0.0.1:5000/api/health'); if(!ok){ console.log('NO_SERVER'); server.kill(); process.exit(1); }
  const port=9224; const profile=path.join(outdir,'edge-cdp-profile');
  const browser=spawn(edge,[`--remote-debugging-port=${port}`,'--headless=new','--disable-gpu','--no-first-run',`--user-data-dir=${profile}`,'about:blank'],{stdio:'ignore'});
  await sleep(3000);
  const ver=await (await fetch(`http://127.0.0.1:${port}/json/version`)).json();
  const ws=new WebSocket(ver.webSocketDebuggerUrl);
  const pending=new Map(); let nextId=1;
  const events=[]; const consoleMsgs=[]; const pageErrors=[]; const responses=[];
  ws.onmessage=(e)=>{ const msg=JSON.parse(e.data); if(msg.id){ const p=pending.get(msg.id); if(p){pending.delete(msg.id); msg.error?p.reject(msg.error):p.resolve(msg.result);} } else { events.push(msg); if(msg.method==='Runtime.consoleAPICalled') consoleMsgs.push(msg.params); if(msg.method==='Runtime.exceptionThrown') pageErrors.push(msg.params); if(msg.method==='Network.responseReceived') responses.push({url:msg.params.response.url,status:msg.params.response.status}); }};
  await new Promise(r=>ws.onopen=r);
  function send(method,params){ const id=nextId++; const pr=new Promise((res,rej)=>pending.set(id,{resolve:res,reject:rej})); cdpSend(ws,id,method,params); return pr; }
  await send('Runtime.enable'); await send('Network.enable'); await send('Page.enable'); await send('Log.enable');
  await send('Page.navigate',{url:'http://127.0.0.1:5000/'}); await sleep(5000);
  const evalRes=async (expr)=>{ const r=await send('Runtime.evaluate',{expression:expr,returnByValue:true,awaitPromise:true}); return r.result?.value; };
  const checks={};
  checks.title=await evalRes('document.title');
  checks.hasParticipant=await evalRes('!!document.getElementById("participantIdInput")');
  checks.hasAge=await evalRes('!!document.getElementById("ageInput")');
  checks.hasEye=await evalRes('!!document.getElementById("eyeSelect")');
  checks.hasPredict=await evalRes('!!document.getElementById("btnPredict")');
  checks.hasDownload=await evalRes('!!document.getElementById("btnDownload")');
  checks.hasStart=await evalRes('!!document.getElementById("btnStart")');
  checks.hasSummary=await evalRes('!!document.getElementById("summaryModal")');
  checks.hasPredictionModal=await evalRes('!!document.getElementById("predictionModal")');
  checks.hasCalibration=await evalRes('!!document.getElementById("calibrationModal")');
  checks.hasNearFar=await evalRes('document.body.innerText.includes("40 cm") && document.body.innerText.includes("80 cm")');
  checks.hasBlur=await evalRes('document.body.innerText.toLowerCase().includes("blurry")');
  // Simulate workflow by calling functions directly in page context
  const workflow={};
  workflow.selectOrder=await evalRes('(function(){ selectOrder(true); return {order:distanceOrder,dist:currentDist,btnStart:!document.getElementById("btnStart").disabled}; })()');
  workflow.start=await evalRes('(function(){ document.getElementById("setSelect").value="0"; startTest(); return {running:testRunning,sizeIndex,letterIndex,dist:currentDist,letter:document.getElementById("letter").textContent}; })()');
  // simulate one full near+far run quickly by fabricating readings and calling finish flow
  workflow.sim=await evalRes(`(async function(){
    // fill current distance quickly
    function fillDist(dist){
      const sizes=getSizes(dist); allReadings[dist]=sizes.map(()=>[]); blurred[dist]={};
      for(let i=0;i<sizes.length;i++){ for(let j=0;j<5;j++){ allReadings[dist][i].push({letter:'E',correct:j<4,rt_ms:700+j*10+i*5}); } blurred[dist][sizes[i]]= (i%2); }
    }
    fillDist('near'); fillDist('far'); currentDist='far'; firstDistDone=true; testRunning=true; sizeIndex=4; letterIndex=5;
    captureCurrentEyeSession = captureCurrentEyeSession; // exists
    // set participant info
    document.getElementById('participantIdInput').value='P_BROWSER';
    document.getElementById('ageInput').value='25';
    document.getElementById('eyeSelect').value='right';
    captureCurrentEyeSession();
    document.getElementById('eyeSelect').value='left';
    // create left session as copy
    eyeSessions.left=JSON.parse(JSON.stringify(eyeSessions.right)); eyeSessions.left.eye='left';
    updateEyeStatus();
    // build payload
    const payload=buildPredictionPayload();
    // call predict via fetch
    const resp=await fetch('/api/predict',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});
    const data=await resp.json();
    renderPrediction(data);
    return {status:resp.status, ok:data.ok, n:data.n_eyes, eyes:data.results?.map(r=>({eye:r.eye,sphere:r.sphere_d_mean,p:r.classification.p_myopia_mean})), modalActive:document.getElementById('predictionModal').classList.contains('active'), predictBtnDisabled:document.getElementById('btnPredict').disabled};
  })()`);
  checks.postPredict=workflow.sim;
  checks.downloadFn=await evalRes('typeof downloadCSV==="function"');
  // trigger CSV creation check by intercepting
  const csvCheck=await evalRes(`(function(){
    let captured=null; const orig=URL.createObjectURL; URL.createObjectURL=(b)=>{captured=b; return 'blob:test';};
    const aClick=HTMLAnchorElement.prototype.click; let clicked=false; HTMLAnchorElement.prototype.click=function(){clicked=true;};
    try{ downloadCSV(); } finally { URL.createObjectURL=orig; HTMLAnchorElement.prototype.click=aClick; }
    return {clicked,captured:!!captured};
  })()`);
  checks.csv=csvCheck;
  // console/page errors
  checks.consoleErrors=consoleMsgs.filter(m=>m.type==='error').map(m=>m.args?.map(a=>a.value||a.description).join(' '));
  checks.pageErrors=pageErrors.map(e=>e.exceptionDetails?.text+' '+(e.exceptionDetails?.exception?.description||''));
  fs.writeFileSync(path.join(outdir,'browser_checks.json'),JSON.stringify({checks,workflow,responses:responses.slice(-30),consoleMsgs:consoleMsgs.slice(-30)},null,2));
  console.log(JSON.stringify({ok:checks.postPredict?.ok,consoleErr:checks.consoleErrors.length,pageErr:checks.pageErrors.length}));
  ws.close(); browser.kill(); server.kill();
}
run().catch(e=>{ console.error(e); process.exit(1); });
