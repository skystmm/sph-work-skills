// Executed inside the guarded OpenCLI session. All returned fields are checks.
async function editor(action, a) {
  const wait = ms => new Promise(r=>setTimeout(r,ms));
  const visible = e => e.offsetWidth && e.offsetHeight && getComputedStyle(e).visibility!=='hidden';
  const find = (s,t) => [...document.querySelectorAll(s)].filter(e=>visible(e) &&
    (t===undefined || e.innerText.trim()===t));
  const fail = msg => {throw Error(msg)};
  const one=(s,t)=>{
    const els=find(s,t);
    if(els.length!==1 || els[0].disabled)fail('控件不唯一或不可用 '+s);
    return els[0];
  };
  const titleSel='input[placeholder*="填写标题"]', edSel='.tiptap.ProseMirror[contenteditable=true]';
  const eq=(x,y)=>JSON.stringify(x)===JSON.stringify(y);
  const coverSel='.cover-plugin-preview .default';
  const topicNames=ed=>[...ed.querySelectorAll('.tiptap-topic')].map(t=>t.textContent.replace(/\[话题\]#$/,''));
  const clean=node=>{
    const n=node.cloneNode(true);
    n.querySelectorAll('.content-hide').forEach(x=>x.remove());
    return n.textContent.replace(/\u00a0/g,' ');
  };
  const read=()=>{
    const text=document.body.innerText;
    const ed=find(edSel)[0],title=find(titleSel)[0],thumb=document.querySelector(coverSel);
    const raw=ed?[...ed.children].map(clean).join('\n').trim():'';
    const tags=ed?topicNames(ed):[];
    const v=find('.player.video video')[0];
    const field=document.querySelector('.declaration-control')?.innerText.trim();
    const box=find('.draft-title')[0]?.innerText.match(/\((\d+)\)/);
    const inp=document.querySelector('input.upload-input[type=file][accept*=".mp4"]');
    return {
      blank:!!(inp&&!inp.files.length&&!ed&&inp.parentElement.innerText.includes('拖拽视频到此或点击上传')&&
        !/继续编辑|恢复草稿|重新编辑/.test(text)&&!find('.draft-drawer').length),
      count:box?Number(box[1]):null, drawer:find('.draft-drawer').length===1,
      form:!!(ed&&title),empty:!!(ed&&title&&!title.value&&!raw),
      title:title?.value===a.title, exact:raw===a.text,
      base:raw===a.base||raw.startsWith(a.base+'\n\n#'),
      topics:tags.length, topicsOK:eq(tags,a.tags),
      ai:field==='笔记含AI合成内容',declared:!!field && field!=='添加内容类型声明',
      cover:!!thumb?.style.backgroundImage,modal:!!find('button','完成').length,
      ready:!!v&&v.readyState>=2, duration:v?.duration||0,size:[v?.videoWidth||0,v?.videoHeight||0],
      visible:document.visibilityState==='visible', errorOnPage:/视频上传失败|封面上传失败|暂存失败|保存失败|转码失败/.test(text)
    };
  };
  const videoOK=s=>s.ready && Math.abs(s.duration-a.seconds)<0.6 && eq(s.size,a.size);
  const s=read();
  if(action==='status')return s;
  if(s.errorOnPage)fail('页面报告上传或暂存失败');
  if(action==='edit'){
    const row=one('.draft-drawer .draft-title-text',a.title).closest('.draft-item');
    const tm=row?.innerText.trim().match(/^(?:(\d+):)?(\d+):(\d+)\s/);
    if(!tm||Math.abs(Number(tm[1]||0)*3600+Number(tm[2])*60+Number(tm[3])-a.seconds)>1)
      fail('草稿卡片时长不符');
    const btn=[...row.querySelectorAll('.draft-actions .btn')].filter(e=>visible(e)&&e.innerText.trim()==='编辑');
    if(btn.length!==1)fail('无法唯一定位编辑入口');
    btn[0].click();return true;
  }
  if(!s.form||!videoOK(s))fail('编辑器未就绪或视频与定稿不符');
  const title=one(titleSel),ed=one(edSel);
  if(action==='fill'){
    if(!s.empty)fail('编辑框已有内容');
    title.focus();
    Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set.call(title,a.title);
    for(const t of ['input','change'])title.dispatchEvent(new Event(t,{bubbles:true}));
    title.blur();await wait(300);ed.focus();
    const dt=new DataTransfer();dt.setData('text/plain',a.base);
    ed.dispatchEvent(new ClipboardEvent('paste',{clipboardData:dt,bubbles:true,cancelable:true}));
    await wait(420);
    if(!read().title || [...ed.children].map(clean).join('\n').trim()!==a.base)fail('标题或正文粘贴后有差异');
    return true;
  }
  if(!s.title||!s.base)fail('标题或正文与本次定稿不符');
  if(action==='topic'){
    const i=a.index,tag=a.tags[i];
    const expected=a.base+(i?'\n\n'+a.tags.slice(0,i).join(' '):'');
    const current=[...ed.children].map(clean).join('\n').trim();
    if(!tag||current!==expected||!eq(topicNames(ed),a.tags.slice(0,i)))fail('已有标签与定稿不符');
    ed.focus();const sel=window.getSelection();sel.selectAllChildren(ed);sel.collapseToEnd();
    await wait(110);
    if(!i){document.execCommand('insertParagraph');document.execCommand('insertParagraph');}
    for(const c of tag){document.execCommand('insertText',false,c);await wait(95)}
    await wait(930);
    for(let n=0;n<7&&!find('.tippy-content .item .name',tag).length;n++)await wait(350);
    one('.tippy-content .item .name',tag).closest('.item').click();
    await wait(310);
    if(!eq(topicNames(ed),a.tags.slice(0,i+1)))fail('话题未按原名生效');
    return true;
  }
  if(!s.exact||!s.topicsOK)fail('正文、换行或原生话题不符');
  if(action==='declare'&&a.ai&&!s.declared){
    one('.d-option-name','笔记含AI合成内容').click();return true;
  }
  if(a.ai&&!s.ai)fail('AI 声明未保留');
  if(action==='cover'&&!s.modal){
    one(coverSel).scrollIntoView({block:'center'});
    const entry=document.querySelectorAll('.cover-plugin-preview .cover-edit-entry');
    if(entry.length!==1||entry[0].textContent.trim()!=='编辑封面')fail('无法唯一定位编辑封面');
    entry[0].click();return true;
  }
  if(action==='apply'&&s.modal&&document.body.innerText.includes('裁剪')){
    one('button','完成').click();return true;
  }
  if(s.modal||!s.cover)fail('封面编辑未结束或缩略图未就绪');
  if(action==='play'){
    const v=one('.player.video video');
    if(!v.paused||!s.visible)fail('请将本次预览页置于前台并暂停');
    const muted=v.muted,pos=v.currentTime;
    try{
      v.muted=true;await Promise.race([v.play(),wait(3700)]);await wait(1650);
      return {played:!v.error&&(v.currentTime>pos+0.15||v.ended),seconds:v.currentTime,duration:v.duration,size:[v.videoWidth,v.videoHeight]};
    }finally{v.pause();v.currentTime=pos;v.muted=muted}
  }
  if(action==='save'){
    // OpenCLI 2.0.3 XHS draft adapter's save-only method for the closed web component.
    if(find('[role=dialog],.d-drawer,.d-modal').length)fail('请先核对页面弹窗');
    const b=one('xhs-publish-btn');
    if(typeof b._onSave!=='function')fail('暂存入口变化，保留现场');
    b._onSave();return true;
  }
  fail('当前阶段不支持该操作');
}
