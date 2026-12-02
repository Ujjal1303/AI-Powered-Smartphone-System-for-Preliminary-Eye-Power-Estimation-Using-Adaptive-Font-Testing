const fs=require("fs"); const path=require("path"); const {spawn}=require("child_process");
const ROOT=process.cwd(); const outdir=path.join(ROOT,"integrated_app/tests/browser_artifacts");
const edge="C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe"; const py=path.join(ROOT,".venv/Scripts/python.exe");
function sleep(ms){return new Promise(r=>setTimeout(r,ms));}
async function waitHealth(url,timeout=180000){const t0=Date.now(); while(Date.now()-t0<timeout){try{const r=await fetch(url,{signal:AbortSignal.timeout(10000)}); if(r.ok) return true;}catch{} await sleep(1000);} return false;}
(async()=>{
 const server=spawn(py,["integrated_app/serve_waitress.py"],{cwd:ROOT,stdio:"ignore"});
 if(!await waitHealth("http://127.0.0.1:5000/api/health")){console.log("no"); server.kill(); process.exit(1);}
 const port=9236; const browser=spawn(edge,[`--remote-debugging-port=${port}`,"--headless=new","--disable-gpu",`--user-data-dir=${path.join(outdir,"pui6")}`,"about:blank"],{stdio:"ignore"});
 await sleep(3000);
 const list=await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
 const ws=new WebSocket((list.find(t=>t.type==="page")||list[0]).webSocketDebuggerUrl);
 const pending=new Map(); let id=1; const net=[]; const consoleMsgs=[]; const pageErrors=[];
 ws.onmessage=e=>{const m=JSON.parse(e.data); if(m.id){const p=pending.get(m.id); pending.delete(m.id); m.error?p.reject(m.error):p.resolve(m.result);} else { if(m.method==="Network.requestWillBeSent" && m.params.request.url.includes("/api/predict")) net.push({type:"req",postData:(m.params.request.postData||"")}); if(m.method==="Network.responseReceived" && m.params.request && m.params.request.url && m.params.request.url.includes("/api/predict")){} if(m.method==="Network.responseReceived" && m.params.response.url.includes("/api/predict")) net.push({type:"resp",status:m.params.response.status,reqId:m.params.requestId}); if(m.method==="Runtime.consoleAPICalled") consoleMsgs.push(m.params); if(m.method==="Runtime.exceptionThrown") pageErrors.push(m.params); }};
 await new Promise(r=>ws.onopen=r);
 const send=(method,params={})=>{const i=id++; const pr=new Promise((res,rej)=>pending.set(i,{resolve:res,reject:rej})); ws.send(JSON.stringify({id:i,method,params})); return pr;};
 await send("Runtime.enable"); await send("Page.enable"); await send("Network.enable"); await send("Network.setCacheDisabled",{cacheDisabled:true});
 await send("Page.navigate",{url:"http://127.0.0.1:5000/?ui6="+Date.now()}); await sleep(7000);
 const ev=async ex=> (await send("Runtime.evaluate",{expression:ex,returnByValue:true,awaitPromise:true})).result.value;
 const r=await ev(`(async()=>{try{
   function fillDist(dist){const sizes=getSizes(dist); allReadings[dist]=sizes.map(()=>[]); blurred[dist]={}; for(let i=0;i<sizes.length;i++){for(let j=0;j<5;j++){allReadings[dist][i].push({letter:'E',correct:j<4,rt_ms:650+i*20+j*5});} blurred[dist][sizes[i]]=(i%2);}}
   // Right eye
   selectOrder(true); document.getElementById('setSelect').value='0'; startTest();
   fillDist('near'); fillDist('far'); currentDist='far'; firstDistDone=true; testRunning=true; sizeIndex=4; letterIndex=5;
   document.getElementById('participantIdInput').value='P_UI'; document.getElementById('ageInput').value='24';
   document.getElementById('eyeSelect').value='right'; currentEye='right';
   finishTest(); await new Promise(r=>setTimeout(r,8000));
   const finishModal=document.getElementById('predictionModal').classList.contains('active');
   const finishContent=document.getElementById('predictionContent').innerText;
   // Left eye - run again
   document.getElementById('eyeSelect').value='left'; currentEye='left';
   selectOrder(true); document.getElementById('setSelect').value='0'; startTest();
   fillDist('near'); fillDist('far'); currentDist='far'; firstDistDone=true; testRunning=true; sizeIndex=4; letterIndex=5;
   // slightly different left eye data
   allReadings.near[0][0].rt_ms=800;
   finishTest(); await new Promise(r=>setTimeout(r,8000));
   const bothContent=document.getElementById('predictionContent').innerText;
   const bothStatus=document.getElementById('predictionStatus').textContent;
   // capture actual responses by calling submitPrediction in controlled states
   const savedRight=JSON.parse(JSON.stringify(eyeSessions.right));
   const savedLeft=JSON.parse(JSON.stringify(eyeSessions.left));
   // right only
   eyeSessions.left=null; updateEyeStatus(); const dr=await submitPrediction();
   // left only
   eyeSessions.left=savedLeft; eyeSessions.right=null; updateEyeStatus(); const dl=await submitPrediction();
   // both
   eyeSessions.right=savedRight; eyeSessions.left=savedLeft; updateEyeStatus(); const db=await submitPrediction();
   return {
     finishModal,
     finishHasSphere:finishContent.includes('Estimated sphere power'),
     finishHasProb:finishContent.includes('Myopia probability'),
     finishHasPct:finishContent.includes('%'),
     bothStatus,bothContentHasOD:bothContent.includes('OD (Right)'), bothContentHasOS:bothContent.includes('OS (Left)'),
     dr:{ok:dr.ok,n:dr.n_eyes,eyes:dr.results.map(x=>x.eye), sphere:dr.results[0].sphere_d_mean, label:dr.results[0].classification.label_by_probability},
     dl:{ok:dl.ok,n:dl.n_eyes,eyes:dl.results.map(x=>x.eye), sphere:dl.results[0].sphere_d_mean, label:dl.results[0].classification.label_by_probability},
     db:{ok:db.ok,n:db.n_eyes,eyes:db.results.map(x=>x.eye)}
   };
 }catch(e){return {error:String(e),stack:(e.stack||'').split('\\n').slice(0,6).join('\\n')}}})()`);
 let bodies=[]; for(const n of net.filter(x=>x.type==="resp")){ try{ const b=await send("Network.getResponseBody",{requestId:n.reqId}); bodies.push({status:n.status,body:JSON.parse(b.body)});}catch(e){ bodies.push({status:n.status,err:String(e)});} }
 const out={r,requestCount:net.filter(n=>n.type==='req').length,consoleErrors:consoleMsgs.filter(m=>m.type==='error').length,pageErrors:pageErrors.length,firstPredictBody:bodies[0]?.body||null};
 fs.writeFileSync(path.join(ROOT,"integrated_app/tests/prediction_ui_e2e_results.json"),JSON.stringify(out,null,2));
 console.log(JSON.stringify({ok:!r.error, finishModal:r.finishModal, both:r.bothContentHasOD&&r.bothContentHasOS, dr:r.dr?.n, dl:r.dl?.n, dlEye:r.dl?.eyes, db:r.db?.n, console:out.consoleErrors, page:out.pageErrors}));
 ws.close(); browser.kill(); server.kill();
})().catch(e=>{console.error(e); process.exit(1)});
