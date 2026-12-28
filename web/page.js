'use strict';
const $=s=>document.querySelector(s), $$=s=>Array.from(document.querySelectorAll(s));
const rawPage='<!doctype html>\n'+document.documentElement.outerHTML;
const data=JSON.parse($('#data').textContent);
const repo='https://github.com/scweos/Escape-file-tools';
let zh=document.documentElement.lang.startsWith('zh');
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
 get:['Get the CLI','获取命令行工具'],base:['Based on','基于原项目'],stage:['Simulate apply &amp; undo','模拟执行与撤回'],
 verify:['Run all 22 checks','复验全部 22 组'],
 skip:['Skip to demo','跳到互动演示'],top:['Overview','概览'],demo:['Live demo','互动演示'],arch:['Architecture','技术架构'],priv:['Privacy','隐私保护'],
 save:['Download HTML','下载 HTML'],topic:['Local file toolkit','本地文件工具'],he:['v0.2.0rc1','候选版 0.2.0rc1'],
 lead:['Preview file cleanup before anything moves. Stage duplicates, sort files and rename them in batches. Undo the latest batch if plans change.','先查看文件整理计划，再决定是否执行。可暂存重复文件、分类归档、批量改名，也能撤回最近一次操作。'],
 try:['Try the demo','体验互动演示'],git:['View source','查看源码'],sheetlabel:['PREVIEW','预览操作'],localio:['LOCAL I/O','本地读写'],
 collapse:['Stack layers','收拢图层'],expand:['Expand layers','展开图层'],
 demoK:['Interactive demo','互动演示'],demoH:['Course handover','课程资料交接'],count:['8 synthetic files','8 个模拟文件'],zip:['Sample ZIP','下载样本 ZIP'],
 story:['An optics lab coordinator inherits eight sample files from email and a learning platform. Which are copies, and which are revisions?','光学实验课交接时，邮箱和教学平台里共有 8 份模拟资料。哪些只是副本，哪些是需要保留的修订版？'],
 dedup:['Deduplicate','内容去重'],organize:['Organize','分类归档'],rename:['Rename','批量改名'],reset:['Reset','重置'],output:['CLI output','命令行输出'],
 dry:['Preview only. No files are changed.','仅预览，不改动任何文件。'],
 how:['The browser processes synthetic files in memory. Check all three commands against recorded Python runs.','浏览器只在内存中处理模拟文件。可一键核对三种命令的 Python 实测记录，或下载样本独立复验。'],
 archK:['Software architecture','技术架构'],archH:['Inside the Python CLI','Python 命令行工具的实现'],
 svg:['Architecture SVG','下载架构图 SVG'],archSub:['Select a module to see the decision it makes and the Python that implements it.','点选模块，查看它负责的判断、实现代码和对应源码行。'],
 stdlib:['Python 3.8+ · Standard library only at runtime','Python 3.8+ · 运行时只依赖标准库'],
 privK:['Privacy & accountability','隐私保护与管理责任'],privH:['Who decides<br>what stays?','哪些文件该保留，<br>由谁决定？'],
 privSub:['An identical syllabus may belong in two course records. A digest can identify a copy. The person responsible for the records decides whether both must stay.','同一份教学大纲可能需要同时保存在两门课的档案中。摘要可以帮助识别副本，是否分别留存，仍由档案负责人判断。'],
 about:['Sources & licenses','源码与许可'],back:['Back to top','回到顶部']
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
$$('[data-save]').forEach(b=>b.onclick=()=>save(rawPage.replace(/<html lang="[^"]+">/,'<html lang="'+(zh?'zh-Hans':'en')+'">'),'text/html;charset=utf-8',fileName));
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
$('#layerBtn').onclick=e=>{let b=e.currentTarget; const stacked=b.classList.toggle('stacked');b.setAttribute('aria-pressed',stacked);
 let label=b.querySelector('.stackcontrol span');label.dataset.key=stacked?'expand':'collapse'; label.textContent=T(label.dataset.key); b.setAttribute('aria-label',label.textContent)};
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
 keep:L('Keep','保留'),dup:L('Copy','副本'),other:L('Distinct','内容不同'),size:L('Unique size','大小唯一'),
 review:L('Review','需复核'),suffix:L('Suffix','已避让'),ready:L('Preview','预览'),stay:L('In place','保持原位')}}
function stat(n,label){return `<div><strong>${n}</strong><span>${label}</span></div>`}
function renderControls(){
 const opts=(a,v)=>a.map(k=>`<option ${k===v?'selected':''}>${k}</option>`).join('');
 const right=mode==='r'?`<label>${L('Prefix','前缀')}<select id="prefix">${opts(['lab_','optics_','unit_'],prefix)}</select></label><label>${L('Start at','起始编号')}<select id="start">${opts([1,10,100],start)}</select></label>`:'';
 $('#controls').innerHTML=mode==='d'?'':`<label class="switch"><input type="checkbox" id="rec" ${rec[mode]?'checked':''}><span></span>${L('Include subfolders','包含子目录')}</label>${right}`;
 if($('#rec'))$('#rec').onchange=e=>{rec[mode]=e.target.checked;run('rec')};
 if($('#prefix'))$('#prefix').onchange=e=>{prefix=e.target.value;run('prefix')};
 if($('#start'))$('#start').onchange=e=>{start=Number(e.target.value);run('start')};
}
function renderTable(){
 const d=mode==='d',r=mode==='r',rows=state.rows;
 const top=d?[L('File','文件'),L('Size','字节数'),'SHA-256',L('Finding','判断')]:[L('Current path','原路径'),L('Proposed path','预览路径'),L('Check','检查')];
 const badge=labels();
 $('#table').innerHTML=`<table class="${d?'dedup':'plans'}"><thead><tr>${top.map(h=>`<th scope="col">${h}</th>`).join('')}</tr></thead><tbody>${rows.map((f,i)=>`<tr data-idx="${i}" class="${selected===f.p?'chosen':''}"><td><button type="button" data-select="${i}" aria-pressed="${selected===f.p}" aria-controls="detail">${fileIcon(f.p)}<span>${f.p.replaceAll('/','/<wbr>')}</span></button></td>${d?`<td>${f.bytes.length} B</td><td class="mono">${f.digest?f.digest.slice(0,8)+'…':'—'}</td>`:`<td class="dest">${f.dest.replaceAll('/','/<wbr>')}</td>`}<td><span class="badge ${f.code}">${badge[f.code]}</span></td></tr>`).join('')}</tbody></table>`;
 $$('#table tr[data-idx]').forEach(tr=>tr.onclick=()=>{
  selected=rows[Number(tr.dataset.idx)].p;
  $$('#table tr[data-idx]').forEach(a=>{a.classList.toggle('chosen',a===tr);a.querySelector('button').setAttribute('aria-pressed',a===tr)});
  inspect();announce();
  if(matchMedia('(max-width: 850px)').matches&&$('#detail').getBoundingClientRect().top>innerHeight*.69)$('#detail').scrollIntoView({block:'start'});
 });
 $('#stats').innerHTML=stat(rows.length,L('Files','文件'))+(d?
  stat(state.hashCount,state.full?L('Hashed','已算摘要'):L('References','参考摘要'))+stat(state.groups.length,L(state.groups.length===1?'Match group':'Match groups','重复组'))+stat(state.saved+' B',L('Copy size','副本字节')):
  r?stat(start,L('First number','起始编号'))+stat(start+rows.length-1,L('Last number','末尾编号'))+stat(new Set(rows.map(f=>prefixPath(f.p))).size,L('Folders','目录')):
  stat(new Set(rows.map(f=>prefixPath(f.dest))).size,L('Target folders','目标目录'))+stat(rows.filter(f=>f.dest!==f.planned).length,L('Suffixed','加后缀'))+stat(rows.filter(f=>f.dest!==f.p).length,L('Moves','移动数')));
}
function verdict(f){
 if(f.p===email)return edited?L('One byte changed, and both files still have 26 bytes. The duplicate count drops from two groups to one.','教室号从 204 变成 205，文件仍为 26 字节。摘要不同，重复组从 2 组减为 1 组。'):L('This attachment matches agenda.txt despite its different name. Change the room number to test the match.','邮件附件和 agenda.txt 名称不同，内容却完全相同。试着改动教室号，看看判断如何变化。');
 if(f.p===lms)return L('The learning platform lists Room 206. The name and size match agenda.txt, but the contents differ. Keep both versions for review.','教学平台写的是 206 室。文件名、大小都与根目录的 agenda.txt 相同，内容却有差异。应保留两个版本供核对。');
 if(f.code==='size')return L('No other sample has this byte length. The first pass excludes it before any content hashing.','这份样本的字节数独一无二。第一轮已将它排除，无须计算内容摘要。');
 if(f.code==='keep')return L('The first path in lexical order is marked KEEP. That rule makes the choice repeatable. It says nothing about which version was approved.','同组路径按字典序排列，首项标作 KEEP。这条规则可以复现，但无法判断哪一份经过审批。');
 if(f.code==='dup')return L('The v2 label suggests a revision, yet the bytes match rubric.csv. Check the record context before removing either file.','文件名带有 v2，字节却与 rubric.csv 相同。处理前仍要核对两份材料各自的归档用途。');
 return L('The same byte length makes these files candidates. Different SHA-256 digests keep them out of a duplicate group.','字节数相同，只说明这几份文件需要继续比对。摘要不同，不能归为同一组副本。');
}
function fingerprint(f){
 const pair=state.rows.find(x=>x.p===(f.p===original?email:f.p===email||f.p===lms?original:f.p==='rubric.csv'?'rubric_v2.csv':'rubric.csv'));
 if(!pair?.digest||!f.digest)return '';
 const same=pair.digest===f.digest;
 const rows=[pair,f].map(r=>`<div class="barcodeRow"><span>${r.p}</span><span class="barcode" aria-hidden="true">${r.digest.match(/../g).map(x=>`<i style="opacity:${(.12+parseInt(x,16)/255*.88).toFixed(3)}"></i>`).join('')}</span></div>`).join('');
 return `<div class="prints" role="img" aria-label="${pair.p} / ${f.p} · ${same?L('Equal SHA-256 digests','SHA-256 摘要相同'):L('Different SHA-256 digests','SHA-256 摘要不同')}"><div class="printlabel"><span>${L('One block per digest byte','每格对应一个摘要字节')}</span><b class="${same?'':'different'}">${same?L('Identical','摘要相同'):L('Different','摘要不同')}</b></div>${rows}</div>`;
}
function inspect(){
 const f=state.rows.find(q=>q.p===selected);
 let html=`<div class="detail-head"><span class="mini">${L('File inspector','文件核验')}</span><span class="mono">${f.bytes.length} B</span></div><h3>${fileIcon(f.p)}${f.p}</h3>`;
 if(mode==='d'){
  const sample=esc(f.value.trimEnd()).replace(/Room 20(\d)/,'Room 20<mark>$1</mark>');
  html+=`<pre class="sample">${sample}</pre><p>${verdict(f)}</p>`;
  if(f.digest){
   html+=fingerprint(f)+`<div class="digest"><div><b>SHA-256</b><button class="plain" id="copyhash">${icon('copy')}${L('Copy hash','复制摘要')}</button></div><code id="fullhash">${f.digest}</code></div>`;
  }else html+=`<div class="skiphash">${icon('info')}${L('No digest computed','未计算摘要')}</div>`;
  html+=`<button class="btn experiment" id="mutate">${icon(edited?'reset':'swap')}${edited?L('Restore one byte','还原 1 个字节'):L('Change one byte','改动 1 个字节')}<span class="mono">${edited?'205 → 204':'204 → 205'}</span></button><div class="caption">email/welcome.txt · UTF-8 · LF</div>`;
 }else{
  let reason='';
  if(mode==='o'){
   reason=f.dest===f.p?L('Already in the correct folder. This file stays in place.','文件已在对应目录，保持原位。'):
    f.dest!==f.planned?L('A file or earlier move already uses that name. The preview reserves each destination before choosing the next suffix.','已有文件或本批次的另一项移动占用目标名。预览会逐个预留路径，再给后续同名文件加数字后缀。'):
    !ext(f.p)?L('With no extension to use as a folder name, README goes to no_extension.','README 没有扩展名，统一归入 no_extension 目录。'):
    L('Only the folder name is lowercased. The original filename keeps its spelling and extension.','只将扩展名转成小写用作目录名。文件名和原扩展名保持不变。');
  }else reason=L('Files are sorted by their full paths. A sequence number, padded to at least four digits, replaces the stem. Each file stays in its existing folder.','按完整路径排序后，用前缀与至少四位的补零序号生成文件主名。文件保留在原目录，最后一个扩展名不变。');
  html+=`<div class="pathpair"><code>${f.p}</code>${icon('arr')}<code>${f.dest}</code></div><p>${reason}</p>`;
  html+=`<div class="tip ${''}">${icon('info')}<span>${mode==='o'?(rec.o?L('Compare all three agenda.txt rows. The existing file stays put. The other two get distinct names.','对照三份 agenda.txt。原位置上的文件不动，另两份各有一个新文件名。'):L('Include subfolders to see what happens when several files share a name.','打开“包含子目录”，观察多份同名文件的目标路径。')):L('The tool also supports a date, suffix and string replacement on the new stem.','原程序还支持日期、后缀及对新文件主名的字符串替换。')}</span></div>`;
 }
 $('#detail').innerHTML=html;
 if($('#mutate'))$('#mutate').onclick=()=>{edited=!edited;selected=email;run('mutate')};
 if($('#copyhash'))$('#copyhash').onclick=async()=>{
  try{await navigator.clipboard.writeText(f.digest);notify(L('Digest copied','摘要已复制'))}
  catch{const s=window.getSelection(),r=document.createRange();r.selectNodeContents($('#fullhash'));s.removeAllRanges();s.addRange(r);notify(L('Digest selected. Use Copy.','已选中摘要，请复制。'))}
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
 $('#proof').innerHTML=icon(ok?'check':'info')+(ok?L('Matches Python output','与 Python 实测一致'):state.full?L('Output differs · inspect','输出不同，请核对'):L('Web Crypto unavailable · reference only','Web Crypto 不可用 · 仅展示预存摘要'))+icon('chev');
 $('#proof').classList.toggle('warn',!ok);
 $('#samples').setAttribute('aria-label',T('zip')+' · '+L('Room ','教室号 ')+(edited?'205':'204'));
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
 rec={o:false,r:false};edited=false;prefix='lab_';start=1;setMode('d');notify(L('Original samples and settings restored','已恢复初始样本和设置'));
};
function showLog(){
 const help=mode==='d'?L('The browser groups equal-size files and uses Web Crypto for SHA-256. It checks byte counts and full digests against Python hashlib, then checks groups, KEEP paths and duplicate bytes against the CLI.','浏览器按大小分组，以 Web Crypto 计算 SHA-256。字节数和完整摘要与 Python hashlib 对照，重复组、保留路径和副本字节数与命令行结果对照。'):
 mode==='o'?L('The comparison checks every source and destination, independent of traversal order. A file already in the correct folder stays in place.','逐项核对源路径与目标路径，不依赖遍历顺序。已归档的文件保持原位。'):
 L('The comparison checks every ordered source and destination path.','按顺序逐一核对原路径与目标路径。');
 const records=L('Recorded with Python ','实测环境为 Python ')+data.python+L(' on eight synthetic files. The local plan ID is omitted.','，样本共 8 份。记录省略本机计划编号。');
 dialog(L('Python dry run','Python 实测预览'),`<p>${records}</p><div class="logmeta"><code>${data.version}</code> · ${mode==='d'?L('Email room ','邮件教室号 ')+(edited?'205':'204'):L('Paths only. Changing the room leaves this plan unchanged.','只涉及路径，修改教室号不影响计划。')}</div><pre class="terminal" lang="en"><span>$ ${esc(command())}</span>\n\n${esc(state.log.trimEnd())}</pre><p>${state.full?help:L('Web Crypto is unavailable in this viewer. Digests come from the Python reference. Open the downloaded HTML in a current browser to recompute them.','当前查看器无法使用 Web Crypto。此处显示 Python 参考摘要，请用现代浏览器打开下载的 HTML 重新计算。')}</p><button id="zipagain" class="btn small subtle">${icon('download')}${T('zip')}</button>`);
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
  const tests=[['d','dedup',L('Original files and one changed byte','原始样本与单字节改动')],['o','organize',L('Top level and subfolders','顶层目录与递归归档')],['r','rename',L('3 prefixes × 3 start values × 2 scopes','3 种前缀 × 3 个起始编号 × 2 种扫描范围')]];
  const content=tests.map(([k,key,sub])=>{
   const records=results.filter(r=>r.key.startsWith(k));
   const matched=records.filter(r=>r.result==='match').length;
   return `<section class="rungroup"><h4>${T(key)}<span>${matched} / ${records.length}</span></h4><div class="runhelp">${sub}</div>${records.map(r=>{
    const desc=k==='d'?L('Room ','教室号 ')+r.email_room:k==='o'?(r.key==='o1'?L('Recursive','包含子目录'):L('Top level','仅顶层目录')):r.command.replace('tidystage rename ./handover ','').replace(' --json','');
    return `<details><summary>${icon(r.result==='match'?'check':'info')}<span>${esc(desc)}</span><em>${r.result==='match'?L('Match','一致'):r.result==='reference_only'?L('Reference only','仅参考'):L('Mismatch','有差异')}</em>${icon('plus')}</summary><pre class="terminal" lang="en"><span>$ ${esc(r.command)}</span>\n\n${esc(r.python_stdout.trimEnd())}</pre></details>`;
   }).join('')}</section>`;
  }).join('');
  const caption=L('Browser previews are checked against recorded Python '+data.python+' runs of TidyStage '+data.version+'. Expand a row for the recorded output. The JSON report includes both sides of each comparison.','将浏览器现场生成的预览与 TidyStage '+data.version+' 在 Python '+data.python+' 下的实测记录进行核对。展开任意一项可查看原始输出，JSON 报告包含每项的两份结果。');
  const limit=limited?`<p>${L('Web Crypto is unavailable. The two digest checks are excluded from the match count.','Web Crypto 不可用，两项摘要测试未计入通过数。')}</p>`:'';
  const scope=L('Deduplication checks sizes, SHA-256 digests, duplicate groups, keep paths and byte totals. Organization checks path pairs. Renaming checks the ordered filenames printed by the CLI.','去重核对字节数、SHA-256、重复分组、保留路径和可释放字节总数。归档核对源路径和目标路径。重命名按顺序核对命令行输出的文件名。');
  dialog(L('Verification report','核验报告'),`<div class="runtop"><div><strong>${good} / ${results.length}</strong><span>${L('Previews matched','预览结果一致')}</span></div><button id="json" class="btn small subtle">${icon('download')}${L('Save JSON','下载 JSON')}</button></div><p>${caption}</p>${limit}<p>${scope}</p>${content}`);
  $('#json').onclick=()=>save(JSON.stringify({
    base_project:repo,base_commit:data.sha,version:data.version,python_version:data.python,
    context:'In-memory synthetic files. Plan IDs omitted. Browser results checked against captured Python previews. Duplicate hashes are compared with hashlib references. Rename comparisons use the ordered paths printed by the CLI. Unchanged files are omitted from CLI moves.',
    fixtures:data.files,variant:'Change the last digit of Room 204 to 5 in email/welcome.txt for test d1 only.',
    matches:good,total:results.length,checks:results
   },null,2),'application/json','TidyStage-verification.json');
 }catch(error){
  dialog(L('Verification unavailable','无法核验'),esc(error.message));
 }finally{button.disabled=false;button.removeAttribute('aria-busy')}
}
$('#verify').onclick=verifyAll;

let picked='dedup';
function nodes(){return {
 cli:['terminal',L('Command routing','命令分派'),L('Parse once, dispatch once','解析参数，分派命令'),L('The entry point resolves the directory and calls one command. Deduplication includes subfolders by default. Moving and renaming require an explicit recursive option.','入口统一解析目录和参数，按选择调用一个子命令。去重默认递归，归档和重命名需显式开启递归。'),59,68],
 dedup:['duplicate',L('Content matching','内容去重'),L('Size first, then SHA-256','先按大小筛选，再算 SHA-256'),L('The size check rules out three of the eight samples. Python reads the remaining five in 1 MiB chunks, groups equal SHA-256 digests and keeps the first path in lexical order.','本例中，按大小筛选先排除了 8 份样本中的 3 份。Python 对其余 5 份按 1 MiB 分块读取并计算 SHA-256。每组相同摘要的文件按路径字典序保留第一份。'),15,21],
 organize:['folder',L('Extension folders','扩展名归档'),L('A folder for each extension','每个扩展名对应一个目录'),L('A lowercase extension becomes the folder name. Recursive mode flattens the directory tree, so a preview is the place to check for lost folder context.','以小写扩展名作为目录名。递归模式会合并原有层级，预览时要确认目录承载的课程或学期信息能否保留。'),8,14],
 rename:['edit',L('Batch naming','批量改名'),L('Predictable sequences','按固定顺序生成编号'),L('Sorting paths fixes the order. The new stem uses a prefix, padded number and suffix. An optional date and replacement are applied before the last extension is restored.','按路径排序后，由前缀、补零序号和后缀生成主名。可再加日期并对新主名做字符串替换，最后拼回末尾扩展名。'),16,25],
 utils:['code',L('Shared planning','共用规划'),L('Reserve each target once','预先分配目标路径'),L('The planner considers existing files and earlier moves. The next file gets a distinct destination even during a preview.','规划时同时检查已有文件与本轮计划。即使是同批预览，后来的同名文件也会分配到不同的路径。'),139,150],
 journal:['reset',L('Apply and undo','执行与撤回'),L('Verify before moving','移动前核验'),L('A journal is written before moving files. Undo checks identity, content and path availability. Each batch needs a quiet local directory and a backup.','执行前先写本地记录。撤回时检查文件身份、内容和路径占用情况。请使用无其他进程写入的本机目录，并另留备份。'),116,124]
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
 $('#codepanel').innerHTML=`<div class="source-head"><span class="mini">${picked}.py · L${a}–${b}</span><span class="mini">0.2.0rc1</span></div><h3>${title}</h3><p>${desc}</p>${excerpt(picked,a,b)}<button id="openpy" class="plain">${icon('code')}${L('Read full module','阅读完整模块')}${icon('chev')}</button>`;
 $('#openpy').onclick=()=>{
  dialog(picked+'.py  /  0.2.0rc1',`<p>${L('Python source included offline.','本地内嵌的 Python 源码。')} </p>${excerpt(picked,1,undefined,true)}`);
 };
}
function cases(){
 const items=[
 [L('Academic administration','教务与档案交接'),L('Before handing over an assessment folder, compare the approved rubric with its “v2” copy. If both records serve different purposes, keep both paths. Keep the approval record alongside the final rubric.','交接考核材料时，可先比对已审批的评分标准与标为“v2”的文件。如果两者分属不同归档环节，即使内容相同也应按要求分别保留，并将审批记录与定稿一并交接。')],
 [L('Learning technology','教学平台与资源迁移'),L('When moving a course between learning platforms, compare exported files with emailed revisions. Check filenames against links in the course before renaming. Flattening folders can erase the distinction between terms.','迁移课程时，可先比对平台导出资料和邮件修订稿，再核对课件链接是否引用原文件名。递归归档会合并目录，原来依靠目录区分的学期信息可能随之丢失。')],
 [L('Local processing and privacy','本地处理与隐私'),L('The Python modules operate on local files and print paths to the terminal. Keep those logs private. SHA-256 compares content and does not encrypt it. This demo uses only synthetic data, reads no user files and makes no background requests. GitHub links open externally.','Python 模块在本机处理文件，会把路径打印到终端，日志也需妥善保管。SHA-256 用于内容比对，不能加密资料。演示只处理模拟数据，不读取个人文件，不发起后台请求。主动点击 GitHub 链接才会访问外部网站。')],
 [L('What changes on disk?','实际执行与限制'),L('Preview is the default. With <code>--apply</code>, duplicate files move to <code>.tidystage/held</code> inside the same directory tree. This frees no disk space. The journal contains paths and hashes. Keep it private. Use <code>--summary</code> to share counts only. A changed file or occupied original path blocks undo. Keep a separate backup.','默认只预览。加 <code>--apply</code> 后，重复文件会移动到当前目录的 <code>.tidystage/held</code>，不释放磁盘空间。日志含路径和摘要，请妥善保管。可用 <code>--summary</code> 仅分享统计。内容改变或原路径被占用时，撤回操作会停止。请另留备份。')]
 ];
 let was=$$('#cases details').map(d=>d.open);
 $('#cases').innerHTML=items.map(([name,txt],i)=>`<details ${(was.length?was[i]:i===0)?'open':''}><summary>${name}${icon('plus')}</summary><p>${txt}</p></details>`).join('');
}
$('#about').onclick=()=>{
 const prov=L('TidyStage 0.2.0rc1 is a candidate based on Escape File Tools by scweos. Select a module in the architecture section to read the candidate source. The GitHub link below identifies the published baseline.','TidyStage 0.2.0rc1 是基于 scweos 的 Escape File Tools 制作的候选版。点选架构图模块可阅读本版源码，下方 GitHub 链接指向原项目基线。');
 dialog(T('about'),`<p>${prov}</p><h4>${external(repo+'/tree/'+data.sha,'scweos / Escape-file-tools')}</h4><code class="hashid">${data.sha}</code><p>${L('All examples use synthetic data. Recorded Python results omit the machine-specific plan ID. The browser computes previews in JavaScript.','只使用模拟材料。Python 实测记录省略本机计划编号，网页用 JavaScript 实时复算预览。')}</p><h4>TidyStage · MIT</h4><pre class="license">${esc(data.source.LICENSE)}</pre><h4>Inter · SIL Open Font License</h4><pre class="license">${esc(data.ofl)}</pre>`)
};
$('#getcli').onclick=()=>{
 dialog('TidyStage · 0.2.0rc1',`<p>${L('Download the self-contained Python application. Use a current Python 3 interpreter. Run this demo from the download folder to stage and restore disposable samples.','下载单文件 Python 程序。请使用较新的 Python 3，在下载目录运行下面的演示。程序只在临时目录中创建、暂存并恢复模拟文件。')}</p><button class="btn primary small" id="downloadpyz">${icon('download')}tidystage.pyz</button><h4>${L('Recorded demo run','内置演示实测输出')}</h4><pre class="terminal"><span>$ python3 tidystage.pyz demo</span>\n\n${esc(data.cliDemo.trim())}</pre><p>${L('On Windows, use py in place of python3. Before working with real data, back up the directory and review the preview. Staging requires local hard-link support.','在 Windows 上可用 py 替代 python3。处理实际文件前请先备份并核对预览。暂存需要本地文件系统支持硬链接。')}</p><div class="mini">SHA-256</div><code class="hashid">${data.binaryDigest}</code>`);
 $('#downloadpyz').onclick=()=>save(decode('pyz'),'application/octet-stream','tidystage.pyz');
};
$('#stage').onclick=()=>{
 const records=state.rows.filter(f=>f.dest&&f.dest!==f.p);
 const input=new Map(paths.map(p=>[p,contents(p,edited)])), virtual=new Map(input);
 const title=L('In-memory rehearsal','内存模拟');
 const move=(src,dst)=>{
  if(!virtual.has(src)||virtual.has(dst))throw new Error(L('Path conflict','路径冲突'));
  virtual.set(dst,virtual.get(src));virtual.delete(src);
 };
 try{
  for(const f of records)move(f.p,f.dest);
  const plan=records.map(f=>esc(f.p)+'  →  '+esc(f.dest)).join('\n');
  const count=records.length;
  const detail=mode==='d'?L('Copies are held under .tidystage/held. All eight files still exist. No space is freed.','副本移到 .tidystage/held，8 份文件都保留，不释放空间。'):L('Only the paths change. Contents are preserved.','只改变文件路径，保留原始内容。');
  dialog(title,`<div id="simulation"><h3>${L('Simulated moves','模拟移动')} · ${count}</h3><p>${detail}</p><pre class="terminal">${plan}</pre><button id="reverse" class="btn primary small">${icon('reset')}${L('Undo this batch','撤回这批操作')}</button></div>`);
  $('#reverse').onclick=()=>{
   for(const f of [...records].reverse())move(f.dest,f.p);
   const equal=[...input].filter(([p,v])=>virtual.get(p)===v).length;
   $('#simulation').innerHTML=`<h3>${equal} / ${input.size} · ${L('Paths and contents restored','路径和内容已恢复')}</h3><p>${L('Each simulated path and its contents were compared with the starting state. No local files were accessed.','已逐项对照模拟文件的初始路径和内容，演示未读取本机文件。')}</p><pre class="terminal">${[...input].map(([p,v])=>(virtual.get(p)===v?'✓  ':'×  ')+esc(p)).join('\n')}</pre><button id="done" class="btn subtle small">${L('Return to preview','返回预览')}</button>`;
   $('#done').onclick=()=>$('#modal').close();$('#done').focus();
  };
 }catch(e){dialog(title,esc(e.message))}
};
function language(v){
 clearTimeout(tipTimer);$('#note').classList.remove('seen');
 zh=v;document.documentElement.lang=zh?'zh-Hans':'en';
 document.title=L('TidyStage — Interactive technical case study · scweos','TidyStage · 互动技术案例 · scweos');
 $$('[data-key]').forEach(e=>e.innerHTML=T(e.dataset.key));
 $('#en').setAttribute('aria-pressed',!v);$('#cn').setAttribute('aria-pressed',v);
 $('#burger').setAttribute('aria-label',L('Menu','菜单'));$('#close').setAttribute('aria-label',L('Close','关闭'));
 $('#layerBtn').setAttribute('aria-label',$('.stackcontrol span').textContent);
 $('#reset').setAttribute('aria-label',T('reset'));$('#svg').setAttribute('aria-label',T('svg'));
 $('.tabs').setAttribute('aria-label',L('Commands','命令'));
 $$('.save').forEach(b=>b.setAttribute('aria-label',T('save')));
 showDiagram();cases();run();
}
$('#en').onclick=()=>language(false);$('#cn').onclick=()=>language(true);
language(zh);spy();
