// Gera fluxo_teste_fuzzy.json a partir de fuzzy_aquario.js:  node gera_fluxo.js
const fs=require('fs');
const func=fs.readFileSync(__dirname+'/fuzzy_aquario.js','utf8');
const tab='fzB_tab';
const casos=[[8,0],[2,0],[0,0],[0,-0.3],[0,0.3],[-2,0],[-8,-0.5]];
const nos=[{id:tab,type:'tab',label:'Parte B - teste do fuzzy',info:'Clique em um inject e veja u e as regras ativas na aba de debug.'},
 {id:'fzB_com',type:'comment',z:tab,name:'Teste manual: {erro [°C], delta_erro [°C/passo]}',info:'',x:260,y:40,wires:[]},
 ...casos.map(([e,d],i)=>({id:'fzB_in'+i,type:'inject',z:tab,name:`e=${e}  de=${d}`,props:[{p:'payload'}],repeat:'',crontab:'',once:false,onceDelay:0.1,topic:'',payload:JSON.stringify({erro:e,delta_erro:d}),payloadType:'json',x:150,y:90+i*50,wires:[['fzB_fz']]})),
 {id:'fzB_fz',type:'function',z:tab,name:'Controlador fuzzy',func,outputs:1,timeout:0,noerr:0,initialize:'',finalize:'',libs:[],x:420,y:240,wires:[['fzB_u','fzB_det']]},
 {id:'fzB_u',type:'debug',z:tab,name:'u (%)',active:true,tosidebar:true,console:false,tostatus:true,complete:'payload',targetType:'msg',statusVal:'payload',statusType:'auto',x:670,y:210,wires:[]},
 {id:'fzB_det',type:'debug',z:tab,name:'pertinências e regras ativas',active:true,tosidebar:true,console:false,tostatus:false,complete:'fuzzy',targetType:'msg',statusVal:'',statusType:'auto',x:730,y:270,wires:[]}];
fs.writeFileSync(__dirname+'/fluxo_teste_fuzzy.json',JSON.stringify(nos,null,1));
