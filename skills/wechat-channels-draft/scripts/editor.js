async function channels(root,op,a){
  const wait=ms=>new Promise(r=>setTimeout(r,ms));
  const visible=e=>e.offsetWidth && e.offsetHeight && getComputedStyle(e).visibility!=='hidden';
  const all=(sel,label)=>[...root.querySelectorAll(sel)].filter(e=>visible(e)&&(!label||e.innerText.trim()===label));
  const stop=error=>{throw Error(error)};
  function one(sel,label){
    const items=all(sel,label);
    if(items.length!==1||items[0].disabled)stop('缺少唯一可用控件 '+(label||sel));
    return items[0];
  }
  const same=(x,y)=>JSON.stringify(x)===JSON.stringify(y);
  const norm=s=>s.replace(/\s+/g,' ').trim();
  const page=location.pathname;
  if(page==='/platform/post/draftListManager'){
    const text=root.querySelector('body')?.innerText||'';
    const m=text.match(/草稿箱\s*[(（](\d+)[)）]/);
    const rows=all('.post-draft-item');
    const wanted=norm(a.text);
    const matches=rows.filter(r=>{
      const v=norm(r.querySelector('.post-title')?.innerText||'');
      return v && (v===wanted || v.startsWith(wanted.slice(0,32)) ||
        (v.length>=12 && wanted.startsWith(v.replace(/…+$/,''))));
    });
    const stat={page:'list',total:m?Number(m[1]):null,rows:rows.length,hits:matches.length};
    if(op==='status')return stat;
    if(op!=='reopen'||stat.total!==a.before+1||stat.hits!==1||stat.total!==stat.rows)
      stop('未能唯一匹配本次新增的草稿');
    const buttons=[...matches[0].querySelectorAll('.opr-item')].filter(e=>
      e.textContent.trim()==='编辑'&&!e.querySelector('[class*=delete]'));
    const edit=buttons.length===1 && buttons[0].querySelector('.weui-desktop-tooltip__wrp');
    if(!edit)stop('编辑入口不唯一');
    edit.click();return true;
  }
  if(page!=='/platform/post/create')stop('请检查账号和当前页面');
  const editor='.input-editor[contenteditable]',title='input[placeholder*="短标题"]';
  const read=()=>{
    const ed=all(editor)[0],t=all(title)[0],v=all('video')[0],img=all('.cover-img-vertical')[0];
    const body=ed?.innerText.replace(/\u00a0/g,' ').replace(/[\u200b\ufeff]/g,'').trim();
    const topics=all('.input-editor .topic').map(e=>e.innerText.trim());
    const mark=all('.mark-tag-select .select-display')[0]?.innerText.trim();
    const upload=all('.single-cover-uploader-wrap img.img-wrap')[0];
    const previews=all('.weui-desktop-dialog img.preview-image');
    const ratio=i=>!!i && Math.abs(i.naturalWidth/i.naturalHeight-0.75)<.01;
    return {
      page:'editor',pending:all('[class*=progress],[class*=upload],[class*=toast],[class*=error]').some(e=>
        /正在上传|上传中|上传失败|转码中|转码失败|上传进度|上传视频失败/.test(e.innerText||'')),blank:!!(ed&&t&&!body&&!t.value&&!root.querySelector('video')&&
        root.querySelector('input[type=file][accept*="video/mp4"]')?.files.length===0),
      hidden:all('.position-display','不显示位置').length===1,
      unscheduled:all('input[type=radio]').some(r=>r.checked&&r.parentElement.innerText.trim()==='不定时'),
      title:t?.value===a.title,body:body===a.text,topics:same(topics,a.tags),topicCount:topics.length,
      empty:!!(ed&&t&&!body&&!t.value),ai:mark==='含AI生成内容',unset:mark==='选择视频标注',
      duration:v?.duration||0,size:[v?.videoWidth||0,v?.videoHeight||0],
      ready:!!v&&v.readyState>=2,foreground:document.visibilityState==='visible',
      cover:ratio(img),coverSize:[img?.naturalWidth||0,img?.naturalHeight||0],
      modal:all('.weui-desktop-dialog').length>0,
      custom:!!(upload && same([upload.naturalWidth,upload.naturalHeight],a.coverSize) &&
        previews.length===2 && previews.every(ratio) && !all('.single-cover-uploader-wrap .initial-wrap').length)
    };
  };
  const s=read();
  if(op==='status')return s;
  if(!s.unscheduled)stop('当前非“不定时”，请核实');
  if(op==='hide'){
    if(!s.blank)stop('不是空白投稿页');
    if(!s.hidden){
      one('.location-name').click();
      await wait(550);
      one('.location-item','不显示位置').click();
    }
    return true;
  }
  if(s.pending||!s.hidden||!s.ready||Math.abs(s.duration-a.seconds)>.6||!same(s.size,a.size))
    stop('请核对位置、视频时长和画幅');
  if(op==='fill'){
    if(!s.empty)stop('已有标题或描述，停止覆盖');
    if(a.ai&&!s.ai){
      if(!s.unset)stop('已有其他标注，请核对');
      one('.mark-tag-select .select-display').click();await wait(520);
      one('.mark-tag-option','含AI生成内容').click();await wait(450);
      if(!read().ai)stop('AI 标注未生效');
    }
    const ti=one(title),ed=one(editor);
    ti.focus();Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set.call(ti,a.title);
    for(const ev of ['input','change'])ti.dispatchEvent(new Event(ev,{bubbles:true}));
    ti.blur();await wait(350);
    ed.focus();document.execCommand('insertText',false,a.text);await wait(600);ed.blur();
    return true;
  }
  if(!(s.title&&s.body&&s.topics))stop('标题、正文或话题不同，请核对原页面');
  if(op==='play'){
    if(!s.cover||s.modal||!s.foreground)stop('请先检查封面和前台播放器');
    const v=one('video');
    if(!v.paused)stop('请先暂停预览');
    const muted=v.muted,pos=v.currentTime;
    try{
      v.muted=true;await Promise.race([v.play(),wait(3500)]);await wait(1550);
      return {played:!v.error&&(v.currentTime>pos+.15||v.ended),duration:v.duration,
        size:[v.videoWidth,v.videoHeight],aiRetained:read().ai};
    }finally{v.pause();v.currentTime=pos;v.muted=muted;}
  }
  if(a.ai&&!s.ai)stop('保存前未见 AI 标注');
  if(op==='cover'&&!s.modal){
    if(!one('.vertical-cover-wrap .cover-tips').innerText.includes('3:4'))stop('封面比例变化');
    one('.vertical-cover-wrap .edit-btn','编辑').click();return true;
  }
  if(op==='apply'&&s.modal&&s.custom){
    one('.cover-set-footer button','确认').click();return true;
  }
  if(op==='save'&&s.cover&&!s.modal&&same(s.coverSize,a.applied)){
    one('button','保存草稿').click();return true;
  }
  stop('页面与当前动作不匹配');
}
