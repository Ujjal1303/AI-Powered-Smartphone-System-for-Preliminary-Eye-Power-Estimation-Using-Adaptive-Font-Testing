const fs=require('fs');
const vm=require('vm');
const html=fs.readFileSync('integrated_app/templates/index.html','utf8');
const m=html.match(/<script>([\s\S]*)<\/script>/);
if(!m){ console.log('no script'); process.exit(1); }
const code=m[1];
const sandbox={console,document:{getElementById:()=>({classList:{add(){},remove(){}},style:{},textContent:'',innerHTML:'',disabled:false,value:'0',appendChild(){}}),addEventListener(){},createElement:()=>({className:'',textContent:'',innerHTML:'',style:{},classList:{add(){},remove(){}},appendChild(){},setAttribute(){}}),body:{}},window:{devicePixelRatio:1},localStorage:{getItem:()=>null,setItem(){}},alert(){},fetch:async()=>({ok:true,json:async()=>({ok:true})}),setInterval:()=>1,clearInterval(){},Blob:class{},URL:{createObjectURL(){return'';},revokeObjectURL(){}},navigator:{}};
try{
  vm.createContext(sandbox);
  new vm.Script(code,{filename:'index.html'}).runInContext(sandbox);
  console.log('SYNTAX_OK');
  for(const k of ['startTest','submitPrediction','downloadCSV','captureCurrentEyeSession','eyeSessions','currentEye','testOrder','nearBlur','farBlur','predictionModal']){
    console.log(k, typeof sandbox[k]);
  }
}catch(e){
  console.log('SYNTAX_ERR');
  console.log(e.stack.split('\n').slice(0,5).join('\n'));
}
