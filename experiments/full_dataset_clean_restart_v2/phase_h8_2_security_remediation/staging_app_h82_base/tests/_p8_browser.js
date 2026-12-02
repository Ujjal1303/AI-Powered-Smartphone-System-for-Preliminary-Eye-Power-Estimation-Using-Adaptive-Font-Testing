const fs=require('fs'); const path=require('path'); const {spawn}=require('child_process');
const ROOT=process.cwd(); const outdir=path.join(ROOT,'integrated_app/tests/browser_artifacts');
fs.mkdirSync(outdir,{recursive:true});
const edge='C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'; const py=path.join(ROOT,'.venv/Scripts/python.exe');
function sleep(ms){return new Promise(r=>setTimeout(r,ms));}
async function waitHealth(url,timeout=180000){const t0=Date.now(); while(Date.now()-t0<timeout){try{const r=await fetch(url,{signal:AbortSignal.timeout(10000)}); if(r.ok) return true;}catch{} await sleep(1000);} return false;}
(async()=>{
 const server=spawn(py,['integrated_app/serve_waitress.py'],{cwd:ROOT,stdio:['ignore','pipe','pipe']});
 server.stdout.pipe(fs.createWriteStream(path.join(outdir,'phase8_waitress_browser_out.log')));
 server.stderr.pipe(fs.createWriteStream(path.join(outdir,'phase8_waitress_browser_err.log')));
 if(!await waitHealth('http://127.0.0.1:5000/api/health')){console.log('no'); server.kill(); process.exit(1);} 
 const port=9230; const browser=spawn(edge,[`--remote-debugging-port=${port}`,'--headless=new','--disable-gpu',`--user-data-dir=${path.join(outdir,'p8w')}`,'about:blank'],{stdio:'ignore'});
 await sleep(3000);
 const list=await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
 const ws=new WebSocket((list.find(t=>t.type==='page')||list[0]).webSocketDebuggerUrl);
 const pending=new Map(); let id=1; const consoleMsgs=[]; const pageErrors=[];
 ws.onmessage=e=>{const m=JSON.parse(e.data); if(m.id){const p=pending.get(m.id); pending.delete(m.id); m.error?p.reject(m.error):p.resolve(m.result);} else { if(m.method==='Runtime.consoleAPICalled') consoleMsgs.push(m.params); if(m.method==='Runtime.exceptionThrown') pageErrors.push(m.params);} };
 await new Promise(r=>ws.onopen=r);
 const send=(method,params={})=>{const i=id++; const pr=new Promise((res,rej)=>pending.set(i,{resolve:res,reject:rej})); ws.send(JSON.stringify({id:i,method,params})); return pr;};
 await send('Runtime.enable'); await send('Page.enable'); await send('Network.enable'); await send('Network.setCacheDisabled',{cacheDisabled:true});
 await send('Page.navigate',{url:'http://127.0.0.1:5000/?p8='+Date.now()}); await sleep(7000);
 const ev=async ex=> (await send('Runtime.evaluate',{expression:ex,returnByValue:true,awaitPromise:true})).result.value;
 const sim=await ev(`(async()=>{try{
  selectOrder(true); document.getElementById('setSelect').value='0'; startTest();
  function fillDist(dist){const sizes=getSizes(dist); allReadings[dist]=sizes.map(()=>[]); blurred[dist]={}; for(let i=0;i<sizes.length;i++){for(let j=0;j<5;j++){allReadings[dist][i].push({letter:'E',correct:j<4,rt_ms:700+i*10});} blurred[dist][sizes[i]]=i%2;}}
  fillDist('near'); fillDist('far'); currentDist='far'; firstDistDone=true; testRunning=true; sizeIndex=4; letterIndex=5;
  document.getElementById('participantIdInput').value='P8_BROWSER'; document.getElementById('ageInput').value='25';
  document.getElementById('eyeSelect').value='right'; currentEye='right'; captureCurrentEyeSession();
  eyeSessions.left=JSON.parse(JSON.stringify(eyeSessions.right)); eyeSessions.left.eye='left'; updateEyeStatus();
  const payload=buildPredictionPayload();
  const resp=await fetch('/api/predict',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});
  const data=await resp.json(); renderPrediction(data);
  let csvOk=false; const orig=URL.createObjectURL; URL.createObjectURL=(b)=>{csvOk=true; return 'blob:test';}; const ac=HTMLAnchorElement.prototype.click; let clicked=false; HTMLAnchorElement.prototype.click=function(){clicked=true;}; try{ downloadCSV(); } finally { URL.createObjectURL=orig; HTMLAnchorElement.prototype.click=ac; }
  return {ok:data.ok,status:resp.status,n:data.n_eyes,eyes:data.results?.map(r=>({eye:r.eye,sphere:+r.sphere_d_mean.toFixed(4),p:+r.classification.p_myopia_mean.toFixed(4)})),modal:document.getElementById('predictionModal').classList.contains('active'),csv:{csvOk,clicked}};
 }catch(e){return {error:String(e),stack:(e.stack||'').split('\\n').slice(0,4).join('\\n')}}})()`);
 const checks={consoleErrors:consoleMsgs.filter(m=>m.type==='error').map(m=>(m.args||[]).map(a=>a.value||a.description||a.type).join(' ')), pageErrors:pageErrors.map(e=>(e.exceptionDetails?.text||'')+' '+(e.exceptionDetails?.exception?.description||'')), sim};
 fs.writeFileSync(path.join(outdir,'phase8_browser_checks.json'),JSON.stringify(checks,null,2));
 console.log(JSON.stringify({ok:sim.ok,consoleErr:checks.consoleErrors.length,pageErr:checks.pageErrors.length}));
 ws.close(); browser.kill(); server.kill();
})().catch(e=>{console.error(e); process.exit(1)});
