// Only for the three stored ZIP members in the embedded fixtures.
// Fixed-width edits leave all lengths, offsets and other members intact.
function changeRoom(raw, room) {
  if (!/^[0-9]{3}$/.test(room)) throw Error('room');
  const out=raw.slice(), v=new DataView(out.buffer);
  const u16=i=>v.getUint16(i,true), u32=i=>v.getUint32(i,true);
  const decode=(start,sz)=>new TextDecoder('ascii').decode(out.subarray(start,start+sz));
  const end=out.length-22;
  if(u32(end)!==0x06054b50 || u16(end+10)!==3)throw Error('fixture');
  let c=u32(end+16);
  for(let j=0;j<3;j++){
    if(u32(c)!==0x02014b50)throw Error('directory');
    if(decode(c+46,u16(c+28))!=='word/document.xml'){
      c+=46+u16(c+28)+u16(c+30)+u16(c+32);
      continue;
    }
    const local=u32(c+42), start=local+30+u16(local+26)+u16(local+28), size=u32(c+24);
    if(u32(local)!==0x04034b50||u16(local+8)!==0||u16(local+6)!==0||
       u32(local+22)!==size||start+size>u32(end+16))throw Error('member');
    const text=decode(start,size), matches=[...text.matchAll(/Room ([0-9]{3})</g)];
    if(matches.length!==1||matches[0][1]===room)throw Error('room');
    out.set(en.encode(room),start+matches[0].index+5);
    let crc=0xffffffff;
    for(const b of out.subarray(start,start+size)){
      crc^=b;
      for(let bit=0;bit<8;bit++)crc=(crc>>>1)^((crc&1)?0xedb88320:0);
    }
    v.setUint32(local+14,~crc,true);
    v.setUint32(c+16,~crc,true);
    return out;
  }
  throw Error('missing');
}

let serial=0, draftRoom='305';
function showEditor(historyOK){
  serial++;
  const box=$("editor"), panel=$("editBody");
  box.hidden=!historyOK;
  panel.replaceChildren();
  if(!historyOK)return;
  $('editTitle').textContent=L("Try it yourself. Save an edited copy","自己試試看，修改教室並另存新檔");
  const previous=data.files[num].lines[2].slice(-3);
  const source=data.histories[choice][num].event;
  panel.innerHTML=`<p>${L('Choose a source from the four files above, then enter a new three-digit room number. The browser creates a Word file and a separate record of this edit.','從上方四份檔案選一份當來源，再輸入三位數的新教室編號。瀏覽器會產生一份 Word 檔，另附這次的操作紀錄。')}</p>
  <div class="row controls"><div><small>${L("Starting file","直接來源")}</small><b id="starting"></b></div><div><small>${L("Current room","原教室")}</small><b>${previous}</b></div>
  <label><small>${L("New room","新教室")}</small><input id="newRoom" type="text" maxlength="3" inputmode="numeric" autocomplete="off"></label>
  <button id="makeCopy" class="primary">${L('Create a new version','建立新版本')}</button></div>
  <div id="edited" aria-live="polite"></div>`;
  $('starting').textContent=tag(num)+'  '+source.name;
  $('newRoom').value=draftRoom;
  $('newRoom').oninput=()=>{draftRoom=$('newRoom').value;serial++;$('edited').replaceChildren();$('makeCopy').disabled=false};
  $('newRoom').onkeydown=e=>{if(e.key==='Enter')$('makeCopy').click()};
  $('makeCopy').onclick=async ()=>{
    const token=++serial, result=$('edited'), room=draftRoom, i=num, channel=choice;
    const history=data.histories[channel], parent=history[i].event;
    result.replaceChildren();
    if(!/^[0-9]{3}$/.test(room)||room===previous){
      result.textContent=L("Enter three digits different from the current room.","請輸入與原教室不同的三位數編號。");
      return;
    }
    $('makeCopy').disabled=true;
    try{
      const file=changeRoom(bytes[i],room);
      const event={type:"tidystage.version.v1",order:history.length,
        id:crypto.randomUUID().replaceAll("-",""),name:"Room "+room+".docx",
        parent:parent.id,action:"save_as",content:await sha(file),sourceContent:await sha(bytes[i]),
        root:parent.root,previous:history.at(-1).digest};
      const digest=await sha(en.encode(canonical(event)));
      if(token!==serial)return;
      if(event.sourceContent!==parent.content||event.content===event.sourceContent)throw Error('content');
      const records=history.concat({event,digest});
      const path=[tag(event.order)];
      let p=parent;
      while(p){path.unshift(tag(p.order));p=history.find(r=>r.event.id===p.parent)?.event}
      const report={history:channel,records,head:digest,firstFourOnly:data.receipts[channel],
                    newEventAnchored:false};
      result.innerHTML=`<div class="edit-result"><b>${path.join(" → ")}　·　${event.name}</b>
       <p id="direct"></p><small>SHA-256</small><code>${event.content}</code>
       <div class="row"><button id="editedDoc">↓ ${L("Save Word file","下載 Word 檔")}</button><button id="editedLog">↓ ${L("Save history","下載操作紀錄")}</button></div>
       <p>${L("The test receipt covers only the first four records. This new edit stays in this tab until you save it. Changing the selection or language clears the preview.","測試交易僅涵蓋前四筆紀錄。這次修改暫存在分頁中，切換檔案、紀錄或語言前，請先下載新檔和操作紀錄。")}</p></div>`;
      $('direct').textContent=L("Edited from ","直接來源為 ")+parent.name+L(". The first registered file was ","，最早登記的是 ")+history[0].event.name+L(".","。");
      $('editedDoc').onclick=()=>dl(file,event.name,"application/vnd.openxmlformats-officedocument.wordprocessingml.document");
      $('editedLog').onclick=()=>dl(JSON.stringify(report,null,2),"Room "+room+" history.json","application/json");
    }catch{
      if(token===serial)result.textContent=L('The file could not be created in this browser.','這個瀏覽器無法建立新檔案。');
    }finally{if(token===serial)$('makeCopy').disabled=false}
  };
}