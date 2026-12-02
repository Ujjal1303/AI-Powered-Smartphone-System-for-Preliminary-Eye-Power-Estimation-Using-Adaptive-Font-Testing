const fs=require('fs');
const path=require('path');
const {spawn}=require('child_process');
const ROOT=process.cwd();
const outdir=path.join(ROOT,'integrated_app/tests/browser_artifacts');
const edge='C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe';
const py=path.join(ROOT,'.venv/Scripts/python.exe');
function sleep(ms){return new Promise(r=>setTimeout(r,ms));}
async function waitHealth(url,timeout=120000){const t0=Date.now(); while(Date.now()-t0<timeout){try{const r=await fetch(url,{signal:AbortSignal.timeout(10000)}); if(r.ok) return true;}catch{} await sleep(1000);} return false;}
(async()=>{
 const server=spawn(py,['integrated_app/app.py'],{cwd:ROOT,stdio:'ignore'});
 if(!await waitHealth('http://127.0.0.1:5000/api/health')){console.log('no'); process.exit(1);} 
 const port=9227; const browser=spawn(edge,[`--remote-debugging-port=${port}`,'--headless=new','--disable-gpu',`--user-data-dir=${path.join(outdir,'p7')}`,'about:blank'],{stdio:'ignore'});
 await sleep(3000);
 const list=await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
 const ws=new WebSocket((list.find(t=>t.type==='page')||list[0]).webSocketDebuggerUrl);
 const pending=new Map(); let id=1; ws.onmessage=e=>{const m=JSON.parse(e.data); if(m.id){const p=pending.get(m.id); pending.delete(m.id); m.error?p.reject(m.error):p.resolve(m.result);}};
 await new Promise(r=>ws.onopen=r);
 const send=(method,params={})=>{const i=id++; const pr=new Promise((res,rej)=>pending.set(i,{resolve:res,reject:rej})); ws.send(JSON.stringify({id:i,method,params})); return pr;};
 await send('Runtime.enable'); await send('Page.enable');
 await send('Page.navigate',{url:'http://127.0.0.1:5000/'}); await sleep(6000);
 const ev=async ex=> (await send('Runtime.evaluate',{expression:ex,returnByValue:true,awaitPromise:true})).result;
 console.log(await ev('document.getElementById("predictionModal")?true:false'));
 console.log(await ev(`(async()=>{try{selectOrder(true); document.getElementById('setSelect').value='0'; startTest(); function fillDist(dist){const sizes=getSizes(dist); allReadings[dist]=sizes.map(()=>[]); blurred[dist]={}; for(let i=0;i<sizes.length;i++){for(let j=0;j<5;j++){allReadings[dist][i].push({letter:'E',correct:j<4,rt_ms:700});} blurred[dist][sizes[i]]=0;}} fillDist('near'); fillDist('far'); currentDist='far'; firstDistDone=true; testRunning=true; sizeIndex=4; letterIndex=5; document.getElementById('participantIdInput').value='P_BROWSER'; document.getElementById('ageInput').value='25'; captureCurrentEyeSession(); document.getElementById('eyeSelect').value='left'; eyeSessions.left=JSON.parse(JSON.stringify(eyeSessions.right)); eyeSessions.left.eye='left'; updateEyeStatus(); const payload=buildPredictionPayload(); const resp=await fetch('/api/predict',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)}); const data=await resp.json(); renderPrediction(data); return {ok:data.ok,n:data.n_eyes,modal:document.getElementById('predictionModal').classList.contains('active')}; }catch(e){return {error:String(e)}}})()`));
 ws.close(); browser.kill(); server.kill();
})().catch(e=>{console.error(e); process.exit(1)});
