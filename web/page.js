'use strict';
const $=s=>document.querySelector(s), $$=s=>Array.from(document.querySelectorAll(s));
const rawPage='<!doctype html>\n'+document.documentElement.outerHTML;
const data=JSON.parse($('#data').textContent);
const repo='https://github.com/scweos/Escape-file-tools';
let zh=document.documentElement.lang.startsWith('zh') || new URLSearchParams(location.search).get('lang')==='zh-TW';
const L=(a,b)=>zh?b:a;
const icons={
 download:'<path d="M12 3v12m-5-5 5 5 5-5M4 15v4a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-4"/>',
 play:'<path d="M6.8 4.6a1.4 1.4 0 0 1 2.1-1.2L20 10.8a1.4 1.4 0 0 1 0 2.4L8.9 20.6a1.4 1.4 0 0 1-2.1-1.2Z" fill="currentColor" stroke="none"/>',
 github:'<path fill="currentColor" stroke="none" d="M12 .8a11.5 11.5 0 0 0-3.63 22.4c.57.1.78-.25.78-.56v-2.15c-3.2.69-3.88-1.36-3.88-1.36-.52-1.32-1.28-1.67-1.28-1.67-1.05-.71.08-.7.08-.7 1.16.08 1.77 1.18 1.77 1.18 1.03 1.77 2.7 1.26 3.36.96.11-.75.4-1.26.73-1.55-2.55-.29-5.24-1.28-5.24-5.69 0-1.26.45-2.29 1.19-3.09-.12-.3-.51-1.47.11-3.05 0 0 .97-.31 3.17 1.18A11 11 0 0 1 12 6.32c.97 0 1.95.13 2.86.38 2.2-1.49 3.16-1.18 3.16-1.18.63 1.58.24 2.75.12 3.05.74.8 1.18 1.83 1.18 3.09 0 4.42-2.69 5.4-5.26 5.69.42.36.78 1.06.78 2.14v3.15c0 .32.2.67.79.56A11.5 11.5 0 0 0 12 .8Z"/>',
 external:'<path d="M6 18 18 6M6 6h12v12"/>',
 layers:'<path d="m2 7 10-5 10 5-10 5-10-5Zm0 5 10 5 10-5M2 17l10 5 10-5"/>',
 box:'<path d="M3 7 12 2l9 5v10l-9 5-9-5V7Zm0 0 9 5 9-5m-9 5v10M8 4l9 5"/>',
 duplicate:'<rect x="3" y="3" width="13" height="13" rx="3"/><path d="M20 8a3 3 0 0 1 1 2v8a3 3 0 0 1-3 3h-8a3 3 0 0 1-2-1M6.8 9.6l2 2 3.5-4"/>',
 folder:'<path d="M3 6a2 2 0 0 1 2-2h5l2 3h7a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6Zm0 5h18"/>',
 edit:'<path d="M14.5 5.5l4 4M4 20l4-.8 12.5-12.5a1.5 1.5 0 0 0 0-2.1l-1.4-1.4a1.5 1.5 0 0 0-2.1 0L4.8 15.7 4 20ZM12 20h9"/>',
 reset:'<path d="M3 4v6h6M4 9a8.5 8.5 0 1 1 0 6"/>',
 terminal:'<rect x="2" y="4" width="20" height="16" rx="3"/><path d="m6 9 3 3-3 3m6 0h5"/>',
 chev:'<path d="m9 5 7 7-7 7"/>',up:'<path d="M12 20V4m-7 7 7-7 7 7"/>',arr:'<path d="M4 12h16m-6-6 6 6-6 6"/>',
 file:'<path d="M5 4a2 2 0 0 1 2-2h7l5 5v13a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V4ZM13 2v6h6M8 12h8m-8 4h6"/>',
 csv:'<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 9h18M9 9v12m6-12v12m-12-6h18"/>',
 info:'<circle cx="12" cy="12" r="9"/><path d="M12 11v5m0-9v.6"/>',
 git:'<circle cx="12" cy="12" r="5"/><path d="M2 12h5m10 0h5"/>',
 x:'<path d="m5 5 14 14M19 5 5 19"/>', menu:'<path d="M3 6h18M3 12h18M3 18h18"/>',
 check:'<circle cx="12" cy="12" r="9"/><path d="m8 12 3 3 5-6"/>',plus:'<path d="M4 12h16m-8-8v16"/>',
 code:'<path d="M7 7 2 12l5 5m10-10 5 5-5 5M14 4l-4 16"/>',
 shield:'<path d="M3.5 5 12 2l8.5 3v6c0 5-4 9-8.5 11-4.5-2-8.5-6-8.5-11V5Zm4.5 7 3 3 5-6"/>',
 copy:'<rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2"/>',
 swap:'<path d="M3 7h17l-4-4m5 14H4l4 4"/>'
};
const icon=n=>`<svg class="icon" aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" fill="none">${icons[n]}</svg>`;
$$('[data-i]').forEach(n=>n.outerHTML=icon(n.dataset.i));
const dict={
 desktop:['Watch demo','操作示範'],trace:['Trace a revision','追溯版本'],
 feedback:['Give feedback','提供意見'], repeat:['Reproduce the test','重做這項測試'],
 testHeading:['Did every file come back?','每份檔案都回到原位了嗎？'],
 testDetail:['We staged 240 duplicate copies in a folder of 1,200 generated files. After Undo, all 1,200 paths and SHA-256 digests matched the originals.','用 1,200 份模擬檔案測試，將 240 份副本移到暫存區。復原後，逐一核對 1,200 份檔案的路徑與 SHA-256 摘要，全部相符。'],
 headline:['Which copy<br><span>should stay?</span>','重複的檔案，<br><span>該留哪一份？</span>'],
 saveTrial:['Save sample app','下載試用版網頁'],leave:['Back to TidyStage','回到首頁'],
 get:['Python CLI','命令列工具'],base:['Based on','原始專案'],stage:['Simulate apply &amp; undo','模擬執行與復原'],
 verify:['Run all 22 checks','驗證全部 22 組'],
 skip:['Skip to demo','跳到互動示範'],top:['Overview','概覽'],demo:['Verification','驗證結果'],arch:['Architecture','技術架構'],priv:['Privacy','隱私保護'],
 save:['Download HTML','下載 HTML'],topic:['Open-source duplicate finder','開放原始碼的重複檔案比對工具'],he:['v0.5.0b1','測試版 0.5.0b1'],
 lead:['Compare files by content, choose which copies to keep and undo the whole batch. Try it here with sample files. No installation or uploads.','比對檔案內容，選出要保留的副本。改變心意時，整批都能復原。用範例檔案直接試試，免安裝，也不用上傳檔案。'],
 try:['Try 8 files','試用 8 份檔案'],git:['View source','檢視原始碼'],sheetlabel:['PREVIEW','預覽操作'],localio:['LOCAL I/O','本機讀寫'],
 demoK:['Content comparison','比對檔案內容'],demoH:['One digit changes the result','改一個數字，再比對一次'],count:['8 synthetic files','8 份範例檔案'],zip:['Sample ZIP','下載範例 ZIP'],
 story:['Two schedules list different classrooms. The email attachment matches the schedule for Room 204. Change its room number to 205 and compare the SHA-256 digests.','兩份同名課表寫著不同的教室。郵件附件和寫著 204 教室的課表內容相同。試著把附件裡的 204 改成 205，再比對 SHA-256 摘要。'],
 dedup:['Deduplicate','比對檔案內容'],organize:['Organize','分類整理'],rename:['Rename','批次重新命名'],reset:['Reset','重設'],output:['CLI output','命令列輸出'],
 dry:['Preview only. No files are changed.','僅預覽，不變更任何檔案。'],
 how:['The browser processes synthetic files in memory. Check all three commands against recorded Python runs.','瀏覽器只在記憶體中處理範例檔案。你可以一次核對三種指令的 Python 實測紀錄，或下載範例自行驗證。'],
 archK:['Software architecture','技術架構'],archH:['Inside the Python CLI','Python 命令列工具的運作方式'],
 svg:['Architecture SVG','下載架構圖 SVG'],archSub:['Select a module to see the decision it makes and the Python that implements it.','點選模組，查看這段程式如何判斷，以及對應的原始碼行號。'],
 stdlib:['Python 3.8+ · Standard library only at runtime','Python 3.8+ · 執行時只需標準函式庫'],
 privK:['Privacy & accountability','隱私保護與管理責任'],privH:['Who decides<br>what stays?','哪些檔案該保留，<br>由誰決定？'],
 privSub:['An identical syllabus may belong in two course records. A digest can identify a copy. The person responsible for the records decides whether both must stay.','兩門課可能共用同一份教學大綱，但各自需要留存紀錄。內容摘要可協助找出副本，是否分別歸檔，仍須由承辦人判斷。'],
 about:['Sources & licenses','原始碼與授權'],back:['Back to top','回到頁首']
};
const T=k=>L(...dict[k]);
const esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const external=(link,label)=>`<a href="${link}" target="_blank" rel="noopener noreferrer">${label} ${icon('external')}</a>`;
const save=(what,type,name)=>{
 const href=URL.createObjectURL(new Blob([what],{type})),a=document.createElement('a');
 a.href=href; a.download=name; document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(href),60000);
};
const decode=k=>Uint8Array.from(atob(data[k]),ch=>ch.charCodeAt(0));
const fileName='TidyStage.html',fileSVG='TidyStage-Architecture.svg';
$$('[data-save]').forEach(b=>b.onclick=()=>save(rawPage.replace(/<html lang="[^"]+">/,'<html lang="'+(zh?'zh-TW':'en')+'">'),'text/html;charset=utf-8',fileName));
$('#svg').onclick=()=>save(data.diagram,'image/svg+xml;charset=utf-8',fileSVG);
$('#samples').onclick=()=>save(decode(edited?'zip1':'zip0'),'application/zip','Optics-Handover-'+(edited?'205':'204')+'.zip');
const navToggle=on=>{$('#bar').classList.toggle('opened',on);$('#burger').setAttribute('aria-expanded',on)};
$('#burger').onclick=()=>navToggle(!$('#bar').classList.contains('opened'));
document.addEventListener('click',e=>{if(!e.target.closest('#burger'))navToggle(false)});
document.addEventListener('keydown',e=>{if(e.key==='Escape')navToggle(false)});
const sectionLinks=$$('#nav a');
function spy(){
 let current=sectionLinks.filter(a=>$(a.hash).getBoundingClientRect().top<window.innerHeight*.32).pop()||sectionLinks[0];
 if(window.scrollY+window.innerHeight>=document.documentElement.scrollHeight-4)current=sectionLinks.at(-1);
 sectionLinks.forEach(a=>{a.classList.toggle('active',current===a);if(current===a)a.setAttribute('aria-current','location');else a.removeAttribute('aria-current')});
}
window.addEventListener('scroll',spy,{passive:true});window.addEventListener('resize',spy);
const trialPage=()=>new TextDecoder().decode(decode('trial')).replace('<html lang="en">','<html lang="'+(zh?'zh-TW':'en')+'">');
const historyPage=()=>new TextDecoder().decode(decode('history')).replace('<html lang="en">','<html lang="'+(zh?'zh-TW':'en')+'">');
function openTrial(historyMode=false) {
  const frame=$('#trialFrame'), panel=$('#tryPanel');
  const title=historyMode?T('trace'):T('try');
  frame.title=title;
  panel.setAttribute('aria-label',title);
  $('#getTrial span').textContent=historyMode?L('Save history demo','下載版本範例'):T('saveTrial');
  frame.srcdoc=historyMode?historyPage():trialPage();
  $('#getTrial').onclick=()=>save(frame.srcdoc,'text/html;charset=utf-8',historyMode?'TidyStage-History.html':'TidyStage-Try.html');
  panel.showModal();
}
$('#tryNow').onclick=()=>openTrial();
$('#showFolder').onclick=()=>openTrial();
$('#trace').onclick=()=>openTrial(true);
$('#leaveTrial').onclick=()=>$('#tryPanel').close();

function dialog(title,html){
 $('#modal-title').textContent=title; $('#modal-body').innerHTML=html;$('#modal').showModal(); $('#modal-body').scrollTop=0;
}
$('#close').onclick=()=>$('#modal').close();
$('#modal').addEventListener('click',e=>{if(e.target===e.currentTarget){const r=e.target.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)e.target.close()}});
let tipTimer;
function notify(s){const n=$('#note');clearTimeout(tipTimer);n.textContent=s;n.classList.add('seen');tipTimer=setTimeout(()=>n.classList.remove('seen'),2300)}

const original='agenda.txt', email='email/welcome.txt', lms='lms/agenda.txt';
const paths=Object.keys(data.files), base=p=>p.split('/').pop(), prefixPath=p=>p.slice(0,p.length-base(p).length);
const ext=p=>base(p).includes('.')?base(p).slice(base(p).lastIndexOf('.')):'';
const suffixPath=(p,taken)=>{
 let q=p,n=1; const e=ext(p);
 while(taken.has(q.toLowerCase()))q=p.slice(0,p.length-e.length)+'_'+(n++)+e;
 taken.add(q.toLowerCase()); return q;
};
const encoder=new TextEncoder();
let mode='d',selected=email,edited=false,rec={o:false,r:false},prefix='lab_',start=1;
let state=null,job=0;
const order=(a,b)=>a<b?-1:a>b?1:0;
const fileIcon=p=>`<span class="ficon ${ext(p).slice(1).toLowerCase()||'plainfile'}">${icon(ext(p)==='.csv'?'csv':'file')}</span>`;
const active=()=>({m:mode,edit:edited,recur:!!rec[mode],pref:prefix,num:start});
const currentKey=({m,edit,recur,pref,num})=>m==='d'?'d'+Number(edit):m==='o'?'o'+Number(recur):'r'+Number(recur)+pref+num;
function command({m,edit,recur,pref,num}=active()){
 return 'tidystage '+(m==='d'?'dedup':m==='o'?'organize':'rename')+' ./handover'+(m==='r'?' --prefix '+pref+' --start '+num:'')+(recur?' --recursive':'')+' --json';
}
const contents=(p,edit)=>p===email&&edit?data.files[p].replace('204','205'):data.files[p];
function bucket(rows,prop){
 let b=new Map();for(let f of rows){let k=f[prop];if(!b.has(k))b.set(k,[]);b.get(k).push(f)}return b
}
async function evaluateSample(cfg=active()){
 const {m,edit,recur,pref,num}=cfg;
 const key=currentKey(cfg),variant=Number(edit),log=data.logs[key];
 let rows=paths.filter(p=>m==='d'||recur||!p.includes('/')).map(p=>({p,value:contents(p,edit),bytes:encoder.encode(contents(p,edit))}));
 let full=true,ok=true,groups=[],saved=0,hashCount=0;
 if(m==='d'){
  const sizes=new Map();
  for(let f of rows){const n=f.bytes.byteLength;sizes.set(n,(sizes.get(n)||0)+1)}
  const candidates=rows.filter(f=>sizes.get(f.bytes.byteLength)>1);
  hashCount=candidates.length;
  try{
   if(!globalThis.crypto?.subtle)throw new Error('Web Crypto');
   await Promise.all(candidates.map(async f=>{
    const result=await crypto.subtle.digest('SHA-256',f.bytes);
    f.digest=Array.from(new Uint8Array(result),b=>b.toString(16).padStart(2,'0')).join('');
   }));
  }catch{
   full=false;
   for(const f of candidates)f.digest=data.audit[variant].find(a=>a.path===f.p).sha256;
  }
  const match=bucket(candidates,'digest');
  groups=[...match.values()].filter(group=>group.length>1);
  for(const group of groups){
   group.sort((a,b)=>order(a.p,b.p));saved+=group[0].bytes.length*(group.length-1);
   for(const [i,f] of group.entries()){f.keep=group[0].p;f.code=i===0?'keep':'dup'}
  }
  rows.forEach(f=>{f.code=f.code||(f.digest?'other':'size');if(f.code==='dup')f.dest='.tidystage/held/'+f.p});
  ok=ok&&data.audit[variant].every(a=>rows.some(f=>f.p===a.path&&f.bytes.length===a.n&&(f.digest||null)===a.sha256));
 }else{
  rows.sort((a,b)=>order(a.p,b.p));
  const taken=new Set(paths.map(p=>p.toLowerCase()));
  rows.forEach((f,i)=>{
   const e=ext(f.p);
   f.planned=m==='o'?(e.slice(1).toLowerCase()||'no_extension')+'/'+base(f.p):prefixPath(f.p)+pref+String(num+i).padStart(4,'0')+e;
   f.dest=f.planned===f.p?f.p:suffixPath(f.planned,taken);
   f.code=f.dest===f.p?'stay':f.dest!==f.planned?'suffix':'ready';
  });
 }
 const actual=JSON.parse(log), moves=rows.filter(f=>f.dest&&f.dest!==f.p);
 ok=ok&&actual.files===rows.length&&actual.changes===moves.length&&actual.mode==='preview'&&actual.skipped===0
   &&actual.command===({d:'dedup',o:'organize',r:'rename'})[m]
   &&actual.bytes_moved===moves.reduce((t,f)=>t+f.bytes.length,0)
   &&actual.moves.length===moves.length&&moves.every((f,i)=>{
    const found=m==='d'?actual.moves.find(x=>x.from===f.p):actual.moves[i];
    return !!found&&found.from===f.p&&found.to===f.dest&&found.bytes===f.bytes.length
      &&(m!=='d'||found.sha256===f.digest&&found.keep===f.keep);
   });
 if(m==='d')ok=ok&&actual.candidates_hashed===hashCount&&actual.groups===groups.length&&actual.bytes_moved===saved;
 return {key,m,rows,ok,full,groups,saved,hashCount,log};
}
function labels(){return {
 keep:L('Keep','保留'),dup:L('Copy','副本'),other:L('Distinct','內容不同'),size:L('Unique size','大小不同'),
 review:L('Review','需複核'),suffix:L('Suffix','同名已處理'),ready:L('Preview','預覽'),stay:L('In place','保持原位')}}
function stat(n,label){return `<div><strong>${n}</strong><span>${label}</span></div>`}
function renderControls(){
 const opts=(a,v)=>a.map(k=>`<option ${k===v?'selected':''}>${k}</option>`).join('');
 const right=mode==='r'?`<label>${L('Prefix','前綴')}<select id="prefix">${opts(['lab_','optics_','unit_'],prefix)}</select></label><label>${L('Start at','起始編號')}<select id="start">${opts([1,10,100],start)}</select></label>`:'';
 $('#controls').innerHTML=mode==='d'?'':`<label class="switch"><input type="checkbox" id="rec" ${rec[mode]?'checked':''}><span></span>${L('Include subfolders','包含子資料夾')}</label>${right}`;
 if($('#rec'))$('#rec').onchange=e=>{rec[mode]=e.target.checked;run('rec')};
 if($('#prefix'))$('#prefix').onchange=e=>{prefix=e.target.value;run('prefix')};
 if($('#start'))$('#start').onchange=e=>{start=Number(e.target.value);run('start')};
}
function renderTable(){
 const d=mode==='d',r=mode==='r',rows=state.rows;
 const top=d?[L('File','檔案'),L('Size','位元組數'),'SHA-256',L('Finding','判斷')]:[L('Current path','原路徑'),L('Proposed path','預覽路徑'),L('Check','檢查')];
 const badge=labels();
 $('#table').innerHTML=`<table class="${d?'dedup':'plans'}"><thead><tr>${top.map(h=>`<th scope="col">${h}</th>`).join('')}</tr></thead><tbody>${rows.map((f,i)=>`<tr data-idx="${i}" class="${selected===f.p?'chosen':''}"><td><button type="button" data-select="${i}" aria-pressed="${selected===f.p}" aria-controls="detail">${fileIcon(f.p)}<span>${f.p.replaceAll('/','/<wbr>')}</span></button></td>${d?`<td>${f.bytes.length} B</td><td class="mono">${f.digest?f.digest.slice(0,8)+'…':'—'}</td>`:`<td class="dest">${f.dest.replaceAll('/','/<wbr>')}</td>`}<td><span class="badge ${f.code}">${badge[f.code]}</span></td></tr>`).join('')}</tbody></table>`;
 $$('#table tr[data-idx]').forEach(tr=>tr.onclick=()=>{
  selected=rows[Number(tr.dataset.idx)].p;
  $$('#table tr[data-idx]').forEach(a=>{a.classList.toggle('chosen',a===tr);a.querySelector('button').setAttribute('aria-pressed',a===tr)});
  inspect();announce();
  if(matchMedia('(max-width: 850px)').matches&&$('#detail').getBoundingClientRect().top>innerHeight*.69)$('#detail').scrollIntoView({block:'start'});
 });
 $('#stats').innerHTML=stat(rows.length,L('Files','檔案'))+(d?
  stat(state.hashCount,state.full?L('Hashed','已計算摘要'):L('References','參考摘要'))+stat(state.groups.length,L(state.groups.length===1?'Match group':'Match groups','重複群組'))+stat(state.saved+' B',L('Copy size','副本總大小')):
  r?stat(start,L('First number','起始編號'))+stat(start+rows.length-1,L('Last number','結束編號'))+stat(new Set(rows.map(f=>prefixPath(f.p))).size,L('Folders','資料夾')):
  stat(new Set(rows.map(f=>prefixPath(f.dest))).size,L('Target folders','目標資料夾'))+stat(rows.filter(f=>f.dest!==f.planned).length,L('Suffixed','加上後綴'))+stat(rows.filter(f=>f.dest!==f.p).length,L('Moves','移動數')));
}
function verdict(f){
 if(f.p===email)return edited?L('One byte changed, and both files still have 26 bytes. The duplicate count drops from two groups to one.','教室編號從 204 變成 205，檔案仍為 26 位元組。摘要不同，重複群組從 2 組減為 1 組。'):L('This attachment matches agenda.txt despite its different name. Change the room number to test the match.','郵件附件和 agenda.txt 名稱不同，內容卻完全相同。試著變更教室編號，看看判斷如何變化。');
 if(f.p===lms)return L('The learning platform lists Room 206. The name and size match agenda.txt, but the contents differ. Keep both versions for review.','教學平臺寫的是 206 室。檔名、大小都與根目錄的 agenda.txt 相同，內容卻有差異。應保留兩個版本供核對。');
 if(f.code==='size')return L('No other sample has this byte length. The first pass excludes it before any content hashing.','其他檔案的大小都不一樣。第一輪比對就能排除這份檔案，不必計算摘要。');
 if(f.code==='keep')return L('The first path in lexical order is marked KEEP. That rule makes the choice repeatable. It says nothing about which version was approved.','程式按路徑排序，將第一份標示為 KEEP。這個順序可以重現，但無法判斷哪份文件已經核定。');
 if(f.code==='dup')return L('The v2 label suggests a revision, yet the bytes match rubric.csv. Check the record context before removing either file.','檔名多了 v2，內容卻和 rubric.csv 完全相同。整理前請先確認這兩份檔案各自的歸檔用途。');
 return L('The same byte length makes these files candidates. Different SHA-256 digests keep them out of a duplicate group.','檔案大小相同，還要再比對內容。這幾份檔案的摘要不同，應分開保留。');
}
function fingerprint(f){
 const pair=state.rows.find(x=>x.p===(f.p===original?email:f.p===email||f.p===lms?original:f.p==='rubric.csv'?'rubric_v2.csv':'rubric.csv'));
 if(!pair?.digest||!f.digest)return '';
 const same=pair.digest===f.digest;
 const rows=[pair,f].map(r=>`<div class="barcodeRow"><span>${r.p}</span><span class="barcode" aria-hidden="true">${r.digest.match(/../g).map(x=>`<i style="opacity:${(.12+parseInt(x,16)/255*.88).toFixed(3)}"></i>`).join('')}</span></div>`).join('');
 return `<div class="prints" role="img" aria-label="${pair.p} / ${f.p} · ${same?L('Equal SHA-256 digests','SHA-256 摘要相同'):L('Different SHA-256 digests','SHA-256 摘要不同')}"><div class="printlabel"><span>${L('One block per digest byte','每格對應一個摘要位元組')}</span><b class="${same?'':'different'}">${same?L('Identical','摘要相同'):L('Different','摘要不同')}</b></div>${rows}</div>`;
}
function inspect(){
 const f=state.rows.find(q=>q.p===selected);
 let html=`<div class="detail-head"><span class="mini">${L('File inspector','檔案驗證')}</span><span class="mono">${f.bytes.length} B</span></div><h3>${fileIcon(f.p)}${f.p}</h3>`;
 if(mode==='d'){
  const sample=esc(f.value.trimEnd()).replace(/Room 20(\d)/,'Room 20<mark>$1</mark>');
  html+=`<pre class="sample">${sample}</pre><p>${verdict(f)}</p>`;
  if(f.digest){
   html+=fingerprint(f)+`<div class="digest"><div><b>SHA-256</b><button class="plain" id="copyhash">${icon('copy')}${L('Copy hash','複製摘要')}</button></div><code id="fullhash">${f.digest}</code></div>`;
  }else html+=`<div class="skiphash">${icon('info')}${L('No digest computed','未計算摘要')}</div>`;
  html+=`<button class="btn experiment" id="mutate">${icon(edited?'reset':'swap')}${edited?L('Restore one byte','還原 1 個位元組'):L('Change one byte','變更 1 個位元組')}<span class="mono">${edited?'205 → 204':'204 → 205'}</span></button><div class="caption">email/welcome.txt · UTF-8 · LF</div>`;
 }else{
  let reason='';
  if(mode==='o'){
   reason=f.dest===f.p?L('Already in the correct folder. This file stays in place.','檔案已在對應資料夾，保持原位。'):
    f.dest!==f.planned?L('A file or earlier move already uses that name. The preview reserves each destination before choosing the next suffix.','這個位置已有同名檔案，或本批作業已預留該路徑。程式會在檔名後面加上序號，避免覆寫。'):
    !ext(f.p)?L('With no extension to use as a folder name, README goes to no_extension.','README 沒有副檔名，歸到 no_extension 資料夾。'):
    L('Only the folder name is lowercased. The original filename keeps its spelling and extension.','程式以小寫的副檔名建立資料夾，原本的檔名和副檔名都會保留。');
  }else reason=L('Files are sorted by their full paths. A sequence number, padded to at least four digits, replaces the stem. Each file stays in its existing folder.','程式依完整路徑排序，再用前綴和至少四位數的流水號組成主檔名。原本的資料夾和最後一個副檔名都會保留。');
  html+=`<div class="pathpair"><code>${f.p}</code>${icon('arr')}<code>${f.dest}</code></div><p>${reason}</p>`;
  html+=`<div class="tip ${''}">${icon('info')}<span>${mode==='o'?(rec.o?L('Compare all three agenda.txt rows. The existing file stays put. The other two get distinct names.','比對三份 agenda.txt。原位置上的檔案不動，另兩份各有一個新檔名。'):L('Include subfolders to see what happens when several files share a name.','開啟「包含子資料夾」，觀察多份同名檔案的目標路徑。')):L('The tool also supports a date, suffix and string replacement on the new stem.','命令列也支援加上日期、後綴，或取代主檔名中的字串。')}</span></div>`;
 }
 $('#detail').innerHTML=html;
 if($('#mutate'))$('#mutate').onclick=()=>{edited=!edited;selected=email;run('mutate')};
 if($('#copyhash'))$('#copyhash').onclick=async()=>{
  try{await navigator.clipboard.writeText(f.digest);notify(L('Digest copied','摘要已複製'))}
  catch{const s=window.getSelection(),r=document.createRange();r.selectNodeContents($('#fullhash'));s.removeAllRanges();s.addRange(r);notify(L('Digest selected. Use Copy.','已選取摘要，請複製。'))}
 };
}

function announce(){
 $('#status').textContent=[$('#stats').innerText.replace(/\s+/g,' '),selected,$('#detail p').textContent,$('#proof').textContent].join('. ');
}
async function run(focusId){
 const ticket=++job;
 $('#work').setAttribute('aria-busy','true');
 const next=await evaluateSample();
 if(ticket!==job)return;
 state=next;
 if(!state.rows.some(f=>f.p===selected))selected=state.rows[0].p;
 $$('[data-mode]').forEach(b=>{const a=b.dataset.mode===mode;b.setAttribute('aria-selected',a);b.tabIndex=a?0:-1});
 $('#work').setAttribute('aria-labelledby','tab'+mode);
 $('#command').innerHTML=command().split(' ').map(x=>'<span>'+esc(x)+'</span>').join(' ');
 renderControls();renderTable();inspect();
 const ok=state.full&&state.ok;
 $('#proof').innerHTML=icon(ok?'check':'info')+(ok?L('Matches Python output','與 Python 實測一致'):state.full?L('Output differs · inspect','輸出不同，請核對'):L('Web Crypto unavailable · reference only','Web Crypto 無法使用 · 僅顯示預先儲存的摘要'))+icon('chev');
 $('#proof').classList.toggle('warn',!ok);
 $('#samples').setAttribute('aria-label',T('zip')+' · '+L('Room ','教室編號 ')+(edited?'205':'204'));
 $('#work').setAttribute('aria-busy','false');
 if(focusId&&$('#'+focusId))$('#'+focusId).focus({preventScroll:true});
 announce();spy();
}
function setMode(m){mode=m;selected=m==='d'?email:original;run()}
$$('[data-mode]').forEach((btn,i,arr)=>{
 btn.onclick=()=>setMode(btn.dataset.mode);
 btn.onkeydown=e=>{
  const k={ArrowRight:(i+1)%3,ArrowLeft:(i+2)%3,Home:0,End:2}[e.key];
  if(k!==undefined){e.preventDefault();arr[k].focus();setMode(arr[k].dataset.mode)}
 };
});
$('#reset').onclick=()=>{
 rec={o:false,r:false};edited=false;prefix='lab_';start=1;setMode('d');notify(L('Original samples and settings restored','已還原原始範例和設定'));
};
function showLog(){
 const help=mode==='d'?L('The browser groups equal-size files and uses Web Crypto for SHA-256. It checks byte counts and full digests against Python hashlib, then checks groups, KEEP paths and duplicate bytes against the CLI.','瀏覽器按大小分組，以 Web Crypto 計算 SHA-256。位元組數和完整摘要與 Python hashlib 比對，重複群組、保留路徑和副本位元組數與命令列結果比對。'):
 mode==='o'?L('The comparison checks every source and destination, independent of traversal order. A file already in the correct folder stays in place.','逐項核對原路徑與目標路徑，不依賴走訪順序。已歸檔的檔案保持原位。'):
 L('The comparison checks every ordered source and destination path.','按順序逐一核對原路徑與目標路徑。');
 const records=L('Recorded with Python ','實測環境為 Python ')+data.python+L(' on eight synthetic files. The local plan ID is omitted.','，範例共 8 份。紀錄省略本機作業編號。');
 dialog(L('Python dry run','Python 實測預覽'),`<p>${records}</p><div class="logmeta"><code>${data.version}</code> · ${mode==='d'?L('Email room ','郵件教室編號 ')+(edited?'205':'204'):L('Paths only. Changing the room leaves this plan unchanged.','只涉及路徑，修改教室編號不影響作業。')}</div><pre class="terminal" lang="en"><span>$ ${esc(command())}</span>\n\n${esc(state.log.trimEnd())}</pre><p>${state.full?help:L('Web Crypto is unavailable in this viewer. Digests come from the Python reference. Open the downloaded HTML in a current browser to recompute them.','目前檢視器無法使用 Web Crypto。此處顯示 Python 參考摘要，請用現代瀏覽器開啟下載的 HTML 重新計算。')}</p><button id="zipagain" class="btn small subtle">${icon('download')}${T('zip')}</button>`);
 $('#zipagain').onclick=()=>$('#samples').click();
}
$('#log').onclick=showLog;$('#proof').onclick=showLog;
function scenarios(){
 const result=[{m:'d',edit:false},{m:'d',edit:true},{m:'o',recur:false},{m:'o',recur:true}];
 for(const recur of [false,true])for(const pref of ['lab_','optics_','unit_'])for(const num of [1,10,100])result.push({m:'r',num,pref,recur});
 return result;
}
async function verifyAll(){
 const button=$('#verify');button.disabled=true;button.setAttribute('aria-busy','true');
 try{
  const inputs=scenarios();
  const results=await Promise.all(inputs.map(async cfg=>{
   const s=await evaluateSample(cfg);
   const actual=s.m==='d'?{scanned:s.rows.length,hashed:s.full?s.hashCount:0,groups:s.groups.length,duplicate_bytes:s.saved,files:s.rows.map(f=>({path:f.p,bytes:f.bytes.length,sha256:f.digest||null,keep_path:f.keep||null}))}:s.rows.map(f=>({from:f.p,to:f.dest,changed:f.p!==f.dest}));
   return {key:s.key,command:command(cfg),email_room:s.m==='d'&&cfg.edit?205:204,result:s.full?(s.ok?'match':'mismatch'):'reference_only',preview:actual,python_stdout:s.log};
  }));
  const good=results.filter(r=>r.result==='match').length,limited=results.some(r=>r.result==='reference_only');
  const tests=[['d','dedup',L('Original files and one changed byte','原始範例與單一位元組變更')],['o','organize',L('Top level and subfolders','最上層與遞迴歸檔')],['r','rename',L('3 prefixes × 3 start values × 2 scopes','3 種前綴 × 3 個起始編號 × 2 種掃描範圍')]];
  const content=tests.map(([k,key,sub])=>{
   const records=results.filter(r=>r.key.startsWith(k));
   const matched=records.filter(r=>r.result==='match').length;
   return `<section class="rungroup"><h4>${T(key)}<span>${matched} / ${records.length}</span></h4><div class="runhelp">${sub}</div>${records.map(r=>{
    const desc=k==='d'?L('Room ','教室編號 ')+r.email_room:k==='o'?(r.key==='o1'?L('Recursive','包含子資料夾'):L('Top level','僅最上層')):r.command.replace('tidystage rename ./handover ','').replace(' --json','');
    return `<details><summary>${icon(r.result==='match'?'check':'info')}<span>${esc(desc)}</span><em>${r.result==='match'?L('Match','一致'):r.result==='reference_only'?L('Reference only','僅參考'):L('Mismatch','有差異')}</em>${icon('plus')}</summary><pre class="terminal" lang="en"><span>$ ${esc(r.command)}</span>\n\n${esc(r.python_stdout.trimEnd())}</pre></details>`;
   }).join('')}</section>`;
  }).join('');
  const caption=L('Browser previews are checked against recorded Python '+data.python+' runs of TidyStage '+data.version+'. Expand a row for the recorded output. The JSON report includes both sides of each comparison.','將瀏覽器現場產生的預覽與 TidyStage '+data.version+' 在 Python '+data.python+' 下的實測紀錄進行核對。展開任意一項可查看原始輸出，JSON 報告包含每項的兩份結果。');
  const limit=limited?`<p>${L('Web Crypto is unavailable. The two digest checks are excluded from the match count.','Web Crypto 無法使用，兩項摘要測試未計入通過項目。')}</p>`:'';
  const scope=L('Deduplication checks sizes, SHA-256 digests, duplicate groups, keep paths and byte totals. Organization checks path pairs. Renaming checks the ordered filenames printed by the CLI.','重複檔案檢查會核對位元組數、SHA-256、重複分組、保留路徑和副本總大小。歸檔核對原路徑和目標路徑。重新命名按順序核對命令列輸出的檔名。');
  dialog(L('Verification report','驗證報告'),`<div class="runtop"><div><strong>${good} / ${results.length}</strong><span>${L('Previews matched','預覽結果相符')}</span></div><button id="json" class="btn small subtle">${icon('download')}${L('Save JSON','下載 JSON')}</button></div><p>${caption}</p>${limit}<p>${scope}</p>${content}`);
  $('#json').onclick=()=>save(JSON.stringify({
    base_project:repo,base_commit:data.sha,version:data.version,python_version:data.python,
    context:'In-memory synthetic files. Plan IDs omitted. Browser results checked against captured Python previews. Duplicate hashes are compared with hashlib references. Rename comparisons use the ordered paths printed by the CLI. Unchanged files are omitted from CLI moves.',
    fixtures:data.files,variant:'Change the last digit of Room 204 to 5 in email/welcome.txt for test d1 only.',
    matches:good,total:results.length,checks:results
   },null,2),'application/json','TidyStage-verification.json');
 }catch(error){
  dialog(L('Verification unavailable','無法驗證'),esc(error.message));
 }finally{button.disabled=false;button.removeAttribute('aria-busy')}
}
$('#verify').onclick=verifyAll;

let picked='dedup';
function nodes(){return {
 cli:['terminal',L('Command routing','指令分派'),L('Parse once, dispatch once','解析參數，分派指令'),L('The entry point resolves the directory and calls one command. Deduplication includes subfolders by default. Moving and renaming require an explicit recursive option.','程式先讀取路徑與參數，再呼叫指定的功能。尋找重複檔案時預設會檢查子資料夾，分類和重新命名則要另外勾選。'),59,70],
 dedup:['duplicate',L('Content matching','比對檔案內容'),L('Size first, then SHA-256','先按大小篩選，再算 SHA-256'),L('The size check rules out three of the eight samples. Python reads the remaining five in 1 MiB chunks, groups equal SHA-256 digests and keeps the first path in lexical order.','8 份範例中有 3 份的大小各不相同，第一輪就能排除。Python 將其餘 5 份檔案分段讀取，每次讀取 1 MiB 並計算 SHA-256。摘要相同時，預設保留依路徑排序後的第一份。'),14,22],
 organize:['folder',L('Extension folders','依副檔名分類'),L('A folder for each extension','每個副檔名對應一個資料夾'),L('A lowercase extension becomes the folder name. Recursive mode flattens the directory tree, so a preview is the place to check for lost folder context.','程式以小寫的副檔名建立資料夾。納入子資料夾後，原本分開的檔案會放在一起，請先確認是否仍能辨識課程與學期。'),8,14],
 rename:['edit',L('Batch naming','批次重新命名'),L('Predictable sequences','按固定順序編號'),L('Sorting paths fixes the order. The new stem uses a prefix, padded number and suffix. An optional date and replacement are applied before the last extension is restored.','程式依路徑排序，用前綴、流水號和後綴組成主檔名，再接回原本的副檔名。命令列另支援加上日期與取代主檔名中的字串。'),16,24],
 utils:['code',L('Shared planning','目的地檢查'),L('Reserve each target once','預先分配目標路徑'),L('The planner considers existing files and earlier moves. The next file gets a distinct destination even during a preview.','程式會同時檢查現有檔案和本批已預留的路徑。兩份同名檔案要移到同一個資料夾時，預覽就會顯示各自的新檔名。'),192,206],
 journal:['reset',L('Apply and undo','執行與復原'),L('Verify before moving','移動前驗證'),L('A journal is written before moving files. Undo checks identity, content and path availability. Each batch needs a quiet local directory and a backup.','移動前先寫入操作紀錄。復原前再核對檔案識別碼、內容與原路徑。請另外備份，並暫停其他程式的寫入作業。'),117,128]
}}
function branch(name,label,small=false){
 const [glyph,subtitle]=nodes()[name];
 return `<button class="branch ${small?'compact':''}" data-node="${name}" aria-pressed="${name===picked}" aria-controls="codepanel">${icon(glyph)}<span><strong>${name}.py</strong><small>${label||subtitle}</small></span></button>`;
}
function showDiagram(){
 const edge=`<svg viewBox="0 0 600 48" preserveAspectRatio="none" class="wires" aria-hidden="true"><path d="M300 0V48M100 48V34Q100 24 110 24H490Q500 24 500 34V48" fill="none" stroke="currentColor" stroke-width="1.5" vector-effect="non-scaling-stroke"/></svg>`;
 $('#diagram').innerHTML=`<div class="tree">${branch('cli')}${edge}<div class="branches">${branch('dedup','',true)}${branch('organize','',true)}${branch('rename','',true)}</div>${edge}<div class="pairnodes">${branch('utils')}${branch('journal')}</div></div>`;
 $$('[data-node]').forEach(b=>b.onclick=()=>{
  picked=b.dataset.node;showCode();
  if(matchMedia('(max-width: 850px)').matches&&$('#codepanel').getBoundingClientRect().top>innerHeight*.7)$('#codepanel').scrollIntoView({block:'start'});
 });
 showCode();
}
function markCode(line){
 return esc(line).replace(/(&quot;.*?&quot;|#[^\n]*|\b(?:True|False|None|if|for|in|return|or|as|with|while|not|break|continue|else)\b|\b(?:sha256|hexdigest|read|update|ensure_unique_path|find_duplicates|fnmatch|lower|lstrip|split|replace)(?=\())/g,x=>`<span class="${x.startsWith('&')?'str':x.startsWith('#')?'comment':/^[a-z_0-9]+$/.test(x)&&x.length>5?'func':'kw'}">${x}</span>`);
}
function excerpt(name,start,end,full=false){
 const lines=data.source[name+'.py'].split('\n').slice(start-1,end);
 const margin=full?0:Math.min(...lines.filter(x=>x.trim()).map(x=>x.search(/\S/)));
 return `<pre class="python" tabindex="0"><code>${lines.map((l,i)=>`<span class="line"><span aria-hidden="true" class="ln">${start+i}</span><span>${markCode(l.slice(margin))||' '}</span></span>`).join('')}</code></pre>`;
}
function showCode(){
 const [glyph,name,title,desc,a,b]=nodes()[picked];
 $$('[data-node]').forEach(n=>n.setAttribute('aria-pressed',n.dataset.node===picked));
 $('#codepanel').innerHTML=`<div class="source-head"><span class="mini">${picked}.py · L${a}–${b}</span><span class="mini">0.5.0b1</span></div><h3>${title}</h3><p>${desc}</p>${excerpt(picked,a,b)}<button id="openpy" class="plain">${icon('code')}${L('Read full module','閱讀完整模組')}${icon('chev')}</button>`;
 $('#openpy').onclick=()=>{
  dialog(picked+'.py  /  0.5.0b1',`<p>${L('Python source included offline.','本機內嵌的 Python 原始碼。')} </p>${excerpt(picked,1,undefined,true)}`);
 };
}
function cases(){
 const items=[
 [L('Academic administration','教務與檔案交接'),L('Before handing over an assessment folder, compare the approved rubric with its 「v2」 copy. If both records serve different purposes, keep both paths. Keep the approval record alongside the final rubric.','交接課程評量資料時，可先比對已核定的評分標準與標示為「v2」的檔案。若分屬不同的歸檔程序，即使內容相同，仍須依規定分別留存，並將核定紀錄與定稿一併交接。')],
 [L('Learning technology','教學平臺與資源遷移'),L('When moving a course between learning platforms, compare exported files with emailed revisions. Check filenames against links in the course before renaming. Flattening folders can erase the distinction between terms.','搬移課程時，可先比對教學平臺匯出的檔案與電子郵件中的修訂稿，再確認教材連結是否沿用原檔名。合併資料夾後，可能無法再從路徑辨別學期。')],
 [L('Local processing and privacy','本機處理與隱私'),L('The Python modules operate on local files and print paths to the terminal. Keep those logs private. SHA-256 compares content and does not encrypt it. This demo uses only synthetic data, reads no user files and makes no background requests. GitHub links open externally.','Python 在本機處理檔案。命令列會顯示相對路徑，請妥善保管操作紀錄。SHA-256 用來比對內容，沒有加密功能。這個網頁只處理範例，不會讀取個人檔案。點選 GitHub 連結才會開啟外部網站。')],
 [L('What changes on disk?','實際執行與限制'),L('Preview is the default. With <code>--apply</code>, duplicate files move to <code>.tidystage/held</code> inside the same directory tree. This frees no disk space. The journal contains paths and hashes. Keep it private. Use <code>--summary</code> to share counts only. A changed file or occupied original path blocks undo. Keep a separate backup.','預設僅顯示預覽。加 <code>--apply</code> 後，重複檔案會移動到目前資料夾的 <code>.tidystage/held</code>，不釋放磁碟空間。操作紀錄含路徑和摘要，請妥善保管。可用 <code>--summary</code> 僅分享統計。內容改變或原路徑被佔用時，復原操作會停止。請另留備份。')]
 ];
 let was=$$('#cases details').map(d=>d.open);
 $('#cases').innerHTML=items.map(([name,txt],i)=>`<details ${(was.length?was[i]:i===0)?'open':''}><summary>${name}${icon('plus')}</summary><p>${txt}</p></details>`).join('');
}
$('#about').onclick=()=>{
 const prov=L('TidyStage 0.5.0b1 is a candidate based on Escape File Tools by scweos. Select a module in the architecture section to read the candidate source. The GitHub link below identifies the published baseline.','TidyStage 0.5.0b1 是以 scweos 的 Escape File Tools 為基礎開發的候選版本。點選架構圖模組可閱讀本版原始碼，下方 GitHub 連結指向原專案基準版本。');
 dialog(T('about'),`<p>${prov}</p><h4>${external(repo+'/tree/'+data.sha,'scweos / Escape-file-tools')}</h4><code class="hashid">${data.sha}</code><p>${L('All examples use synthetic data. Recorded Python results omit the machine-specific plan ID. The browser computes previews in JavaScript.','這裡只使用模擬資料。Python 實測紀錄已省略本機作業編號。網頁會用 JavaScript 即時重算預覽結果。')}</p><h4>TidyStage · MIT</h4><pre class="license">${esc(data.source.LICENSE)}</pre><h4>Inter · SIL Open Font License</h4><pre class="license">${esc(data.ofl)}</pre>`)
};
$('#desktop').onclick=()=>{
 const steps=L('Choose <b>Try a sample</b> to create eight temporary files. Select the copies to stage, review their destinations, then use <b>Undo</b> to check the original paths and contents.','按「試用範例」建立 8 份暫存檔案。選擇要暫存的副本，確認移動位置，再按「復原」核對原始路徑與檔案內容。');
 const status=L('The recovery test ran on macOS, Windows Server 2022 and Ubuntu 24.04 in GitHub Actions. The desktop builds are still in testing. This browser sample runs in memory.','GitHub Actions 已在 macOS、Windows Server 2022 和 Ubuntu 24.04 完成復原測試。桌面版仍在測試中。此網頁只會變更記憶體中的範例。');
 dialog('TidyStage · 0.5.0b1',`<p>${steps}</p><img id="walk" alt="${L('Select, review, stage and restore two copies.','選取、檢查、暫存並復原兩份副本。')}" style="display:block;width:100%;max-width:635px;border:1px solid #d1ded8;border-radius:12px;margin:14px auto" src="data:image/gif;base64,${data.desktop}"><p>${status}</p><div style="display:flex;flex-wrap:wrap;gap:10px;margin-top:18px"><button id="switchdiagram" class="btn small subtle">${L('See desktop architecture','查看桌面版架構')}</button><button id="nativedownload" class="btn small primary">${L('Download diagram','下載架構圖')}</button></div>`);
 let view=false;
 $('#switchdiagram').onclick=()=>{view=!view;$('#walk').src=view?'data:image/svg+xml;charset=utf-8,'+encodeURIComponent(data.native):'data:image/gif;base64,'+data.desktop;$('#switchdiagram').textContent=view?L('Watch walkthrough','觀看操作示範'):L('See desktop architecture','查看桌面版架構')};
 $('#nativedownload').onclick=()=>save(data.native,'image/svg+xml;charset=utf-8','TidyStage-Desktop.svg')
};
$('#getcli').onclick=()=>{
 dialog('TidyStage · 0.5.0b1',`<p>${L('Download the self-contained Python application. Use a current Python 3 interpreter. Run this demo from the download folder to stage and restore disposable samples.','下載單一檔案 Python 程式。請使用較新的 Python 3，在下載資料夾執行下面的示範。程式只在暫存資料夾中建立、暫存並還原範例檔案。')}</p><button class="btn primary small" id="downloadpyz">${icon('download')}tidystage.pyz</button><h4>${L('Recorded demo run','內建示範實測輸出')}</h4><pre class="terminal"><span>$ python3 tidystage.pyz demo</span>\n\n${esc(data.cliDemo.trim())}</pre><p>${L('On Windows, use py in place of python3. Before working with real data, back up the directory and review the preview. Staging requires local hard-link support.','在 Windows 上可用 py 替代 python3。處理實際檔案前請先備份並核對預覽。暫存需要本機檔案系統支援硬連結。')}</p><div class="mini">SHA-256</div><code class="hashid">${data.binaryDigest}</code>`);
 $('#downloadpyz').onclick=()=>save(decode('pyz'),'application/octet-stream','tidystage.pyz');
};
$('#stage').onclick=()=>{
 const records=state.rows.filter(f=>f.dest&&f.dest!==f.p);
 const input=new Map(paths.map(p=>[p,contents(p,edited)])), virtual=new Map(input);
 const title=L('In-memory rehearsal','記憶體內模擬');
 const move=(src,dst)=>{
  if(!virtual.has(src)||virtual.has(dst))throw new Error(L('Path conflict','路徑衝突'));
  virtual.set(dst,virtual.get(src));virtual.delete(src);
 };
 try{
  for(const f of records)move(f.p,f.dest);
  const plan=records.map(f=>esc(f.p)+'  →  '+esc(f.dest)).join('\n');
  const count=records.length;
  const detail=mode==='d'?L('Copies are held under .tidystage/held. All eight files still exist. No space is freed.','副本移到 .tidystage/held，8 份檔案都保留，不釋放空間。'):L('Only the paths change. Contents are preserved.','只改變檔案路徑，保留原始內容。');
  dialog(title,`<div id="simulation"><h3>${L('Simulated moves','模擬移動')} · ${count}</h3><p>${detail}</p><pre class="terminal">${plan}</pre><button id="reverse" class="btn primary small">${icon('reset')}${L('Undo this batch','復原這批操作')}</button></div>`);
  $('#reverse').onclick=()=>{
   for(const f of [...records].reverse())move(f.dest,f.p);
   const equal=[...input].filter(([p,v])=>virtual.get(p)===v).length;
   $('#simulation').innerHTML=`<h3>${equal} / ${input.size} · ${L('Paths and contents restored','路徑和內容已還原')}</h3><p>${L('Each simulated path and its contents were compared with the starting state. No local files were accessed.','已逐項比對範例檔案的初始路徑和內容，示範未讀取本機檔案。')}</p><pre class="terminal">${[...input].map(([p,v])=>(virtual.get(p)===v?'✓  ':'×  ')+esc(p)).join('\n')}</pre><button id="done" class="btn subtle small">${L('Return to preview','回到預覽')}</button>`;
   $('#done').onclick=()=>$('#modal').close();$('#done').focus();
  };
 }catch(e){dialog(title,esc(e.message))}
};
function language(v){
 clearTimeout(tipTimer);$('#note').classList.remove('seen');
 zh=v;document.documentElement.lang=zh?'zh-TW':'en';
 document.title=L('TidyStage · Find duplicate files and undo cleanup','TidyStage · 比對重複檔案，隨時整批復原');
 $$('[data-key]').forEach(e=>e.innerHTML=T(e.dataset.key));
 $('#en').setAttribute('aria-pressed',!v);$('#cn').setAttribute('aria-pressed',v);
 $('#burger').setAttribute('aria-label',L('Menu','選單'));$('#close').setAttribute('aria-label',L('Close','關閉'));
 $('#showFolder').setAttribute('aria-label',L('Open the sample folder','開啟範例資料夾'));
 $('#reset').setAttribute('aria-label',T('reset'));$('#svg').setAttribute('aria-label',T('svg'));
 $('.tabs').setAttribute('aria-label',L('Commands','指令'));
 $$('.save').forEach(b=>b.setAttribute('aria-label',T('save')));
 showDiagram();cases();run();
}
$('#en').onclick=()=>language(false);$('#cn').onclick=()=>language(true);
language(zh);spy();
function linkedSample(){
  if(!$('#tryPanel').open && ['#try','#history'].includes(location.hash)) {
    const key=location.hash==='#history'?'trace':'tryNow';
    $('#'+key).focus({preventScroll:true});
    openTrial(key==='trace');
  }
}
window.addEventListener('hashchange',linkedSample);
$('#tryPanel').addEventListener('close',()=>{
  if ($('#tryPanel').open) return;
  $('#trialFrame').removeAttribute('srcdoc');
  if(['#try','#history'].includes(location.hash) && location.protocol!=='file:')
    history.replaceState(null,'',location.pathname+location.search);
});
linkedSample();
