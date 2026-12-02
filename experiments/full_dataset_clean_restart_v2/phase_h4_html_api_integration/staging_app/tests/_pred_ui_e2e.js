const fs=require('fs'); const path=require('path'); const {spawn}=require('child_process');
const ROOT=process.cwd(); const outdir=path.join(ROOT,'integrated_app/tests/browser_artifacts');
fs.mkdirSync(outdir,{recursive:true});
const edge='C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'; const py=path.join(ROOT,'.venv/Scripts/python.exe');
function sleep(ms){return new Promise(r=>setTimeout(r,ms));}
async function waitHealth(url,timeout=180000){const t0=Date.now(); while(Date.now()-t0<timeout){try{const r=await fetch(url,{signal:AbortSignal.timeout(10000)}); if(r.ok) return true;}catch{} await sleep(1000);} return false;}
(async()=>{
 const server=spawn(py,['integrated_app/serve_waitress.py'],{cwd:ROOT,stdio:['ignore','pipe','pipe']});
 server.stdout.pipe(fs.createWriteStream(path.join(outdir,'pred_ui_server_out.log')));
 server.stderr.pipe(fs.createWriteStream(path.join(outdir,'pred_ui_server_err.log')));
 if(!await waitHealth('http://127.0.0.1:5000/api/health')){console.log('no'); server.kill(); process.exit(1);}
 const port=9231; const browser=spawn(edge,[`--remote-debugging-port=${port}`,'--headless=new','--disable-gpu',`--user-data-dir=${path.join(outdir,'pui')}`,'about:blank'],{stdio:'ignore'});
 await sleep(3000);
 const list=await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
 const ws=new WebSocket((list.find(t=>t.type==='page')||list[0]).webSocketDebuggerUrl);
 const pending=new Map(); let id=1; const consoleMsgs=[]; const pageErrors=[]; const net=[];
 ws.onmessage=e=>{const m=JSON.parse(e.data); if(m.id){const p=pending.get(m.id); pending.delete(m.id); m.error?p.reject(m.error):p.resolve(m.result);} else {
   if(m.method==='Runtime.consoleAPICalled') consoleMsgs.push(m.params);
   if(m.method==='Runtime.exceptionThrown') pageErrors.push(m.params);
   if(m.method==='Network.responseReceived') net.push({type:'resp',url:m.params.response.url,status:m.params.response.status,reqId:m.params.requestId});
   if(m.method==='Network.requestWillBeSent') net.push({type:'req',url:m.params.request.url,method:m.params.request.method,postData:m.params.request.postData,reqId:m.params.requestId});
 }};
 await new Promise(r=>ws.onopen=r);
 const send=(method,params={})=>{const i=id++; const pr=new Promise((res,rej)=>pending.set(i,{resolve:res,reject:rej})); ws.send(JSON.stringify({id:i,method,params})); return pr;};
 await send('Runtime.enable'); await send('Page.enable'); await send('Network.enable'); await send('Network.setCacheDisabled',{cacheDisabled:true});
 await send('Page.navigate',{url:'http://127.0.0.1:5000/?ui='+Date.now()}); await sleep(7000);
 const ev=async ex=> (await send('Runtime.evaluate',{expression:ex,returnByValue:true,awaitPromise:true})).result.value;
 const r1=await ev(`(async()=>{try{
   selectOrder(true); document.getElementById('setSelect').value='0'; startTest();
   function fillDist(dist){const sizes=getSizes(dist); allReadings[dist]=sizes.map(()=>[]); blurred[dist]={}; for(let i=0;i<sizes.length;i++){for(let j=0;j<5;j++){allReadings[dist][i].push({letter:'E',correct:j<4,rt_ms:650+i*20+j*5});} blurred[dist][sizes[i]]=(i%2);}}
   fillDist('near'); fillDist('far'); currentDist='far'; firstDistDone=true; testRunning=true; sizeIndex=4; letterIndex=5;
   document.getElementById('participantIdInput').value='P_UI'; document.getElementById('ageInput').value='24';
   finishTest();
   await new Promise(r=>setTimeout(r,5000));
   const modal=document.getElementById('predictionModal');
   const summary=document.getElementById('summaryModal');
   return {modalActive:modal.classList.contains('active'), summaryActive:summary.classList.contains('active'), status:document.getElementById('predictionStatus').textContent, contentHasSphere:document.getElementById('predictionContent').innerText.includes('Estimated sphere power'), content:document.getElementById('predictionContent').innerText.slice(0,1200), summaryStatus:document.getElementById('summaryPredictStatus').textContent};
 }catch(e){return {error:String(e),stack:(e.stack||'').split('\\n').slice(0,4).join('\\n')}}})()`);
 let predictBody=null; let predictReq=null;
 for(const n of net){ if(n.type==='req' && n.url.includes('/api/predict')) predictReq=n; }
 for(const n of net){ if(n.type==='resp' && n.url.includes('/api/predict')){ try{ const body=await send('Network.getResponseBody',{requestId:n.reqId}); predictBody=body.body; }catch(e){ predictBody='ERR:'+String(e); } }}
 const r2=await ev(`(async()=>{try{
   closePrediction(); document.getElementById('ageInput').value=''; document.getElementById('summaryModal').classList.add('active');
   try{ await submitPrediction(); }catch(e){}
   await new Promise(r=>setTimeout(r,500));
   return {status:document.getElementById('summaryPredictStatus').textContent, modal:document.getElementById('predictionModal').classList.contains('active')};
 }catch(e){return {error:String(e)}}})()`);
 const r3=await ev(`(async()=>{try{
   document.getElementById('ageInput').value='24';
   const savedLeft=JSON.parse(JSON.stringify(eyeSessions.left));
   delete eyeSessions.left; updateEyeStatus(); const d1=await submitPrediction(); const rightOk=d1.ok && d1.n_eyes===1;
   eyeSessions.left=savedLeft; delete eyeSessions.right; updateEyeStatus(); const d2=await submitPrediction(); const leftOk=d2.ok && d2.n_eyes===1;
   eyeSessions.right=JSON.parse(JSON.stringify(eyeSessions.left)); eyeSessions.right.eye='right'; eyeSessions.left=savedLeft; updateEyeStatus(); const d3=await submitPrediction();
   return {rightOk,leftOk,bothOk:d3.ok&&d3.n_eyes===2};
 }catch(e){return {error:String(e),stack:(e.stack||'').split('\\n').slice(0,4).join('\\n')}}})()`);
 const out={r1,r2,r3,predictReq:predictReq?{url:predictReq.url,method:predictReq.method,postData:(predictReq.postData||'').slice(0,800)}:null,predictBody:(predictBody||'').slice(0,3000),consoleErrors:consoleMsgs.filter(m=>m.type==='error').map(m=>(m.args||[]).map(a=>a.value||a.description||a.type).join(' ')),pageErrors:pageErrors.map(e=>(e.exceptionDetails?.text||'')+' '+(e.exceptionDetails?.exception?.description||'')),netPredict:net.filter(n=>n.url.includes('/api/predict')).map(n=>({type:n.type,status:n.status,method:n.method}))};
 fs.writeFileSync(path.join(outdir,'pred_ui_e2e_raw.json'),JSON.stringify(out,null,2));
 console.log(JSON.stringify({r1ok:!!(r1.modalActive&&r1.contentHasSphere), r2ok:!!(r2.status&&r2.status.includes('unavailable')||r2.status&&r2.status.includes('required')), r3, console:out.consoleErrors.length, page:out.pageErrors.length}));
 ws.close(); browser.kill(); server.kill();
})().catch(e=>{console.error(e); process.exit(1)});
